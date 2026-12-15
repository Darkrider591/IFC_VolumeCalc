"""
High-performance IFC parser for extracting elements, spatial structure, and properties.
Optimized for large files by skipping 3D geometry and utilizing bulk relation lookups.
Supports both standard IFC hierarchies and converted wrapper hierarchies (e.g. Navisworks/Sarex).
"""
from collections import Counter
import os
from typing import Callable, Dict, List, Optional, Set, Tuple, Any
import ifcopenshell
import pandas as pd

from .models import (
    AttributeMetadata,
    DataType,
    ElementRecord,
    PropertySource,
)
from .numeric_utils import (
    is_identifier_property,
    is_quantity_property,
    is_value_present,
    parse_numeric_with_unit,
)


class CancelledException(Exception):
    """Raised when parsing is cancelled by user."""
    pass


class CancellationToken:
    def __init__(self):
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    @property
    def is_cancelled(self) -> bool:
        return self._is_cancelled


class ParseResult:
    def __init__(
        self,
        file_path: str,
        schema: str,
        elements: List[ElementRecord],
        attributes: Dict[str, AttributeMetadata],
        df: pd.DataFrame,
        storeys: List[str],
        ifc_classes: List[str],
        file_size_mb: float,
        is_converted_hierarchy: bool = False,
    ):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.file_size_mb = file_size_mb
        self.schema = schema
        self.elements = elements
        self.attributes = attributes
        self.df = df
        self.storeys = sorted(storeys)
        self.ifc_classes = sorted(ifc_classes)
        self.total_elements = len(elements)
        self.is_converted_hierarchy = is_converted_hierarchy


_WRAPPER_INTERNAL_TYPES = {
    "lcatfconsumer_Mesh",
    "lcatfconsumer_Part",
    "Category",
    "LcOaPartition",
    "lcatfconsumer_Assembly",
    "LcRevitSolid",
    "LcRevitLayer",
    "LcRevitCollection",
}

_WRAPPER_ELEM_TYPES = {
    "Файл",
    "Сборка",
    "Category",
    "Категория",
    "Семейство",
    "Тип",
    "Деталь",
    "Сеть",
    "Твердое тело",
    "IfcExtrudedAreaSolid",
    "IfcMappedItem",
    "IfcFacetedBrep",
    "IfcSite",
    "IfcBuilding",
    "IfcBuildingStorey",
    "IfcProject",
}

_TECH_PSETS = {
    "Элемент",
    "Sarex",
    "Геометрия",
    "Слой",
    "Преобразовать",
    "Материал",
    "Материал Autodesk",
    "Материал Revit",
}

_EXCLUDED_ICON_PREFIXES = ("1(", "2(", "3(", "8(")
_OBJECT_ICON_PREFIXES = ("5(", "6(", "7(")

_SPATIAL_CLASSES = {
    "IfcProject",
    "IfcSite",
    "IfcBuilding",
    "IfcBuildingStorey",
    "IfcSpaceType",
    "IfcDistributionSystem",
}

_ERROR_PLACEHOLDER_MARKERS = (
    "обновите поле",
    "обновить поле",
    "#ошибка",
    "#error",
    "#value!",
    "#ref!",
    "#name?",
    "nan",
)


def _extract_pset_dict(pdef: Any) -> Dict[str, Any]:
    """Extract property or quantity dictionary from IfcPropertySet / IfcElementQuantity."""
    props: Dict[str, Any] = {}
    if pdef.is_a("IfcPropertySet"):
        for prop in (getattr(pdef, "HasProperties", None) or []):
            if prop.is_a("IfcPropertySingleValue"):
                nom = getattr(prop, "NominalValue", None)
                if nom is not None:
                    props[prop.Name] = nom.wrappedValue
            elif prop.is_a("IfcPropertyEnumeratedValue"):
                vals = getattr(prop, "EnumerationValues", None) or []
                if vals:
                    props[prop.Name] = ", ".join(str(v.wrappedValue) for v in vals if v is not None)
            elif prop.is_a("IfcPropertyListValue"):
                vals = getattr(prop, "ListValues", None) or []
                if vals:
                    props[prop.Name] = ", ".join(str(v.wrappedValue) for v in vals if v is not None)
            elif prop.is_a("IfcPropertyBoundedValue"):
                upper = getattr(prop, "UpperBoundValue", None)
                lower = getattr(prop, "LowerBoundValue", None)
                if upper is not None and lower is not None:
                    props[prop.Name] = f"{lower.wrappedValue}..{upper.wrappedValue}"
            elif prop.is_a("IfcComplexProperty"):
                for sub in (getattr(prop, "HasProperties", None) or []):
                    if sub.is_a("IfcPropertySingleValue") and getattr(sub, "NominalValue", None) is not None:
                        props[f"{prop.Name}.{sub.Name}"] = sub.NominalValue.wrappedValue
    elif pdef.is_a("IfcElementQuantity"):
        for qty in (getattr(pdef, "Quantities", None) or []):
            for attr in ("LengthValue", "AreaValue", "VolumeValue", "WeightValue", "CountValue", "TimeValue"):
                val = getattr(qty, attr, None)
                if val is not None:
                    props[qty.Name] = val
                    break
    return props


def _build_bulk_psets(model: Any) -> Tuple[Dict[int, Dict[str, Dict[str, Any]]], Dict[int, str]]:
    """
    Bulk extract all property sets and type mappings in a single linear pass
    over IfcRelDefinesByProperties and IfcRelDefinesByType.
    """
    psets_by_id: Dict[int, Dict[str, Dict[str, Any]]] = {}
    element_to_type: Dict[int, str] = {}
    type_psets: Dict[int, Dict[str, Dict[str, Any]]] = {}

    # 1. Extract type properties first
    try:
        for rel in model.by_type("IfcRelDefinesByType"):
            rel_type = getattr(rel, "RelatingType", None)
            if not rel_type:
                continue
            type_id = rel_type.id()
            type_name = getattr(rel_type, "Name", None) or rel_type.is_a()
            if type_id not in type_psets:
                tps: Dict[str, Dict[str, Any]] = {}
                for pdef in (getattr(rel_type, "HasPropertySets", None) or []):
                    pname = getattr(pdef, "Name", None) or pdef.is_a()
                    extracted = _extract_pset_dict(pdef)
                    if extracted:
                        tps[pname] = extracted
                type_psets[type_id] = tps

            tps = type_psets.get(type_id)
            for elem in (getattr(rel, "RelatedObjects", None) or []):
                eid = elem.id()
                element_to_type[eid] = str(type_name)
                if tps:
                    dst = psets_by_id.setdefault(eid, {})
                    for pname, pdict in tps.items():
                        dst.setdefault(pname, dict(pdict))
    except Exception:
        pass

    # 2. Extract direct element properties (overrides type properties if same key)
    try:
        for rel in model.by_type("IfcRelDefinesByProperties"):
            pdef = getattr(rel, "RelatingPropertyDefinition", None)
            if not pdef:
                continue
            pname = getattr(pdef, "Name", None) or pdef.is_a()
            extracted = _extract_pset_dict(pdef)
            if not extracted:
                continue
            for obj in (getattr(rel, "RelatedObjects", None) or []):
                dst = psets_by_id.setdefault(obj.id(), {})
                if pname in dst:
                    dst[pname].update(extracted)
                else:
                    dst[pname] = dict(extracted)
    except Exception:
        pass

    return psets_by_id, element_to_type


def _detect_data_type(
    values: List[Any],
    meta: AttributeMetadata,
) -> Tuple[DataType, str, int]:
    """
    Detect DataType (NUMERIC, TEXT, BOOLEAN), primary physical unit, and count of invalid values.
    Invalid values are non-empty values that fail strict numeric parsing in a NUMERIC attribute.
    """
    non_null = [v for v in values if is_value_present(v)]
    if not non_null:
        return DataType.TEXT, "", 0

    if is_identifier_property(meta.full_path, meta.display_name):
        return DataType.TEXT, "", 0

    # Check boolean
    bool_count = sum(
        1 for v in non_null
        if isinstance(v, bool) or str(v).strip().lower() in ("true", "false", ".t.", ".f.")
    )
    if bool_count / len(non_null) > 0.8:
        return DataType.BOOLEAN, "", 0

    # Check numeric strictly
    num_count = 0
    units_counter: Counter = Counter()
    has_error_marker = False

    for v in non_null:
        fval, unit = parse_numeric_with_unit(v)
        if fval is not None:
            num_count += 1
            if unit:
                units_counter[unit] += 1
        elif isinstance(v, str):
            low = v.strip().lower()
            if any(marker in low for marker in _ERROR_PLACEHOLDER_MARKERS):
                has_error_marker = True

    is_qty_attr = (meta.source == PropertySource.QUANTITY_SET) or is_quantity_property(meta.display_name)
    ratio = num_count / len(non_null)

    is_numeric = (
        ratio >= 0.5
        or (is_qty_attr and (num_count > 0 or meta.source == PropertySource.QUANTITY_SET))
        or (num_count > 0 and has_error_marker)
    )

    if is_numeric:
        unit = units_counter.most_common(1)[0][0] if units_counter else ""
        invalid_count = len(non_null) - num_count
        return DataType.NUMERIC, unit, invalid_count

    return DataType.TEXT, "", 0


def _resolve_converted_storey(
    elem_id: int,
    psets: Dict[str, Dict[str, Any]],
    parent_map: Dict[int, Any],
    psets_by_id: Dict[int, Dict[str, Dict[str, Any]]],
) -> str:
    """Resolve spatial storey name from direct property sets or ancestor hierarchy."""
    # 1. Direct layer / Revit Level attributes
    direct_layer = str(psets.get("Элемент", {}).get("Слой", "") or "").strip()
    if direct_layer and direct_layer.lower() not in ("undefined", "без уровня"):
        return direct_layer

    revit_level = str(psets.get("Уровень", {}).get("Имя", "") or "").strip()
    if revit_level and revit_level.lower() not in ("undefined", "без уровня"):
        return revit_level

    # 2. Walk up parent hierarchy to locate a spatial storey or Layer node
    curr_id = elem_id
    visited: Set[int] = set()
    for _ in range(12):
        if curr_id in visited:
            break
        visited.add(curr_id)
        parent = parent_map.get(curr_id)
        if not parent:
            break
        pid = parent.id()
        ps = psets_by_id.get(pid, {})
        el_meta = ps.get("Элемент", {})
        el_cls = ps.get("Element", {}).get("IfcClass", "")
        el_tip = str(el_meta.get("Тип", "") or "")
        el_icon = str(el_meta.get("Значок", "") or "").strip()
        if el_icon.startswith("2(") or el_cls == "IfcBuildingStorey" or el_tip == "IfcBuildingStorey":
            cand = getattr(parent, "Name", None) or getattr(parent, "LongName", None) or ""
            if cand and str(cand).strip().lower() not in ("undefined", "деталь", "ifcmappeditem"):
                return str(cand)
            return "Без уровня"
        curr_id = pid
    return "Без уровня"


def parse_ifc_file(
    file_path: str,
    progress_callback: Optional[Callable[[int, str], None]] = None,
    cancel_token: Optional[CancellationToken] = None,
) -> ParseResult:
    """
    Parse an IFC file without loading geometry. Extracts all physical elements,
    their spatial storeys, types, and all properties/quantities.
    Automatically detects converted wrapper hierarchies (Navisworks/Sarex) so
    nested BIM parameters on IfcBuilding/IfcBuildingStorey nodes are captured cleanly.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    file_size_mb = round(os.path.getsize(file_path) / (1024 * 1024), 2)

    if progress_callback:
        progress_callback(5, f"Открытие файла IFC ({file_size_mb} МБ)...")

    if cancel_token and cancel_token.is_cancelled:
        raise CancelledException()

    model = ifcopenshell.open(file_path)
    schema = getattr(model, "schema", "IFC")

    if progress_callback:
        progress_callback(15, "Анализ пространственной структуры и наборов свойств...")

    if cancel_token and cancel_token.is_cancelled:
        raise CancelledException()

    # 1. Bulk mapping: element.id -> Storey Name & parent_map
    element_to_storey: Dict[int, str] = {}
    parent_map: Dict[int, Any] = {}
    try:
        for rel in model.by_type("IfcRelAggregates"):
            ro = getattr(rel, "RelatingObject", None)
            if not ro:
                continue
            for obj in (getattr(rel, "RelatedObjects", None) or []):
                parent_map[obj.id()] = ro
        for rel in model.by_type("IfcRelContainedInSpatialStructure"):
            structure = getattr(rel, "RelatingStructure", None)
            if not structure:
                continue
            structure_name = getattr(structure, "Name", None) or getattr(structure, "LongName", None) or structure.is_a()
            for elem in (getattr(rel, "RelatedElements", None) or []):
                eid = elem.id()
                element_to_storey[eid] = str(structure_name)
                parent_map[eid] = structure
    except Exception:
        pass

    # 2. Bulk property sets and type extraction
    psets_by_id, element_to_type = _build_bulk_psets(model)

    if progress_callback:
        progress_callback(25, "Сбор физических элементов модели...")

    if cancel_token and cancel_token.is_cancelled:
        raise CancelledException()

    # 3. Collect elements (standard vs universal converted wrapper hierarchy)
    all_products = model.by_type("IfcProduct")
    standard_elements = [
        e for e in all_products
        if e.is_a() not in _SPATIAL_CLASSES and not (e.is_a("IfcSpatialStructureElement") and not e.is_a("IfcSpace"))
    ]

    # Universal detection of converted wrapper hierarchy (independent of model size or CAD source)
    is_converted = False
    for e in all_products:
        ps = psets_by_id.get(e.id(), {})
        if "Sarex" in ps:
            is_converted = True
            break
        el_meta = ps.get("Элемент", {})
        if "Значок" in el_meta or "Внутренний тип" in el_meta:
            is_converted = True
            break

    if not is_converted and standard_elements:
        leaf_only_tech = all(
            not any(k not in _TECH_PSETS for k in psets_by_id.get(e.id(), {}).keys())
            for e in standard_elements[:200]
        )
        if leaf_only_tech:
            for e in all_products:
                if e.is_a() in ("IfcBuilding", "IfcBuildingStorey"):
                    if any(k not in _TECH_PSETS for k in psets_by_id.get(e.id(), {}).keys()):
                        is_converted = True
                        break

    elements_to_parse: List[Any] = []
    if is_converted:
        for e in all_products:
            if e.is_a() in ("IfcProject", "IfcSite"):
                continue

            eid = e.id()
            ps = psets_by_id.get(eid, {})
            el_meta = ps.get("Элемент", {})
            icon = str(el_meta.get("Значок", "") or "").strip()
            vtyp = str(el_meta.get("Внутренний тип", "") or "").strip()
            etip = str(el_meta.get("Тип", "") or "").strip()

            elem_pset = ps.get("Element", {})
            real_cls = str(elem_pset.get("IfcClass", "") or "").strip()

            # Exclude explicit spatial/file/layer/collection/geometry wrappers
            if real_cls in _SPATIAL_CLASSES:
                continue
            if icon.startswith(_EXCLUDED_ICON_PREFIXES):
                continue
            if vtyp in _WRAPPER_INTERNAL_TYPES or etip in _WRAPPER_ELEM_TYPES:
                continue

            # Include real BIM object nodes (Composite/Typed objects or nodes with meaningful BIM psets)
            if icon.startswith(_OBJECT_ICON_PREFIXES) or real_cls:
                elements_to_parse.append(e)
            elif any(k not in _TECH_PSETS for k in ps.keys()):
                elements_to_parse.append(e)
            elif not icon and not vtyp and e.is_a() not in _SPATIAL_CLASSES and not (e.is_a("IfcSpatialStructureElement") and not e.is_a("IfcSpace")):
                elements_to_parse.append(e)
    else:
        elements_to_parse = standard_elements

    total_count = len(elements_to_parse)
    if total_count == 0:
        elements_to_parse = standard_elements if standard_elements else all_products
        total_count = len(elements_to_parse)
        is_converted = False

    if progress_callback:
        mode_note = " (вложенные/конвертированные узлы)" if is_converted else ""
        progress_callback(30, f"Найдено {total_count} элементов{mode_note}. Извлечение атрибутов...")

    # 4. Extract element records and properties
    records: List[ElementRecord] = []
    storeys_set: Set[str] = set()
    classes_set: Set[str] = set()

    all_props_values: Dict[str, List[Any]] = {}
    prop_metadata_dict: Dict[str, AttributeMetadata] = {}

    direct_attrs = ["Name", "Tag", "ObjectType", "Description", "PredefinedType"]
    for attr in direct_attrs:
        key = f"Entity.{attr}"
        all_props_values[key] = []
        prop_metadata_dict[key] = AttributeMetadata(
            full_path=key,
            display_name=attr,
            source=PropertySource.DIRECT,
            pset_name=None,
            data_type=DataType.TEXT,
        )

    key_gid = "Entity.GlobalId"
    all_props_values[key_gid] = []
    prop_metadata_dict[key_gid] = AttributeMetadata(
        full_path=key_gid,
        display_name="GlobalId",
        source=PropertySource.DIRECT,
        pset_name=None,
        data_type=DataType.TEXT,
    )

    batch_size = max(1, total_count // 20)

    for idx, elem in enumerate(elements_to_parse):
        if cancel_token and cancel_token.is_cancelled:
            raise CancelledException()

        if idx > 0 and idx % batch_size == 0 and progress_callback:
            pct = 30 + int(50 * (idx / total_count))
            progress_callback(pct, f"Обработка свойств: {idx}/{total_count}...")

        elem_id = elem.id()
        psets = psets_by_id.get(elem_id, {})

        global_id = getattr(elem, "GlobalId", str(elem_id))
        name = getattr(elem, "Name", "") or ""
        tag = getattr(elem, "Tag", "") or ""

        if is_converted:
            elem_pset = psets.get("Element", {})
            el_meta = psets.get("Элемент", {})
            obj_pset = psets.get("Объект", {})
            revit_type_pset = psets.get("Тип в приложении Revit", {})
            etip = str(el_meta.get("Тип", "") or "")

            elem_class = str(elem_pset.get("IfcClass", "") or "")
            if not elem_class:
                elem_class = str(obj_pset.get("Категория", "") or revit_type_pset.get("Категория", "") or "")
            if not elem_class:
                if etip.startswith("Ifc"):
                    elem_class = etip.split()[0]
                elif etip and etip not in _WRAPPER_ELEM_TYPES:
                    elem_class = etip
                else:
                    elem_class = elem.is_a()

            if not tag:
                tag = str(elem_pset.get("Tag", "") or obj_pset.get("Марка", "") or "")

            storey = _resolve_converted_storey(elem_id, psets, parent_map, psets_by_id)

            elem_type = str(elem_pset.get("Description", "") or "")
            if not elem_type:
                elem_type = str(obj_pset.get("Тип", "") or revit_type_pset.get("Имя", "") or "")
            if not elem_type:
                elem_type = element_to_type.get(elem_id, "")
            if not elem_type and etip:
                if etip.startswith(elem_class + " "):
                    elem_type = etip[len(elem_class) + 1:].strip()
                elif etip != elem_class:
                    elem_type = etip
            if not elem_type:
                elem_type = "Не указан"
        else:
            elem_class = elem.is_a()
            storey = element_to_storey.get(elem_id, "Без уровня")
            elem_type = element_to_type.get(elem_id, "Не указан")

        classes_set.add(elem_class)
        storeys_set.add(storey)

        props_map: Dict[str, Any] = {
            "Entity.GlobalId": global_id,
            "Entity.Name": name,
            "Entity.Tag": tag,
            "Entity.ObjectType": getattr(elem, "ObjectType", "") or "",
            "Entity.Description": getattr(elem, "Description", "") or "",
            "Entity.PredefinedType": getattr(elem, "PredefinedType", "") or "",
        }

        for k, v in props_map.items():
            all_props_values[k].append(v if v else None)

        for pset_name, pset_props in psets.items():
            if not isinstance(pset_props, dict):
                continue
            is_qto = pset_name.startswith("Qto_") or "Quantity" in pset_name or pset_name == "BaseQuantities"
            source = PropertySource.QUANTITY_SET if is_qto else PropertySource.PROPERTY_SET

            for prop_name, prop_val in pset_props.items():
                if prop_name == "id":
                    continue
                full_path = f"{pset_name}.{prop_name}"
                props_map[full_path] = prop_val

                if full_path not in all_props_values:
                    all_props_values[full_path] = []
                    prop_metadata_dict[full_path] = AttributeMetadata(
                        full_path=full_path,
                        display_name=prop_name,
                        source=source,
                        pset_name=pset_name,
                    )
                all_props_values[full_path].append(prop_val)

        records.append(
            ElementRecord(
                global_id=global_id,
                ifc_class=elem_class,
                name=name,
                tag=tag,
                storey=storey,
                element_type=elem_type,
                properties=props_map,
            )
        )

    if progress_callback:
        progress_callback(85, "Определение типов данных и проверка корректности...")

    # Detect data types, valid/missing/invalid counts
    for full_path, meta in prop_metadata_dict.items():
        vals = all_props_values.get(full_path, [])
        dtype, unit, invalid_count = _detect_data_type(vals, meta)
        meta.data_type = dtype
        meta.unit = unit
        meta.invalid_count = invalid_count

        non_null_count = sum(1 for v in vals if is_value_present(v))
        if dtype == DataType.NUMERIC:
            valid_count = max(0, non_null_count - invalid_count)
            meta.present_count = valid_count
            meta.missing_count = total_count - non_null_count
        else:
            meta.present_count = non_null_count
            meta.missing_count = total_count - non_null_count

    if progress_callback:
        progress_callback(92, "Создание структуры данных для быстрого поиска...")

    flat_data = []
    for r in records:
        row = {
            "global_id": r.global_id,
            "ifc_class": r.ifc_class,
            "name": r.name,
            "tag": r.tag,
            "storey": r.storey,
            "element_type": r.element_type,
        }
        row.update(r.properties)
        flat_data.append(row)

    df = pd.DataFrame(flat_data)

    if progress_callback:
        progress_callback(100, f"Готово! Обработано {total_count} элементов.")

    return ParseResult(
        file_path=file_path,
        schema=schema,
        elements=records,
        attributes=prop_metadata_dict,
        df=df,
        storeys=list(storeys_set),
        ifc_classes=list(classes_set),
        file_size_mb=file_size_mb,
        is_converted_hierarchy=is_converted,
    )
