"""
Data aggregator for IFC elements and attributes.
Performs grouping, summation, presence analysis, and strict numeric QA/QC validation.
Blocks mathematical aggregation if a numeric attribute contains invalid text values.
"""
from typing import Any, Dict, List, Optional
import pandas as pd

from .models import (
    AggregationSummary,
    AttributeMetadata,
    DataType,
    GroupingMode,
    GroupSummaryRow,
)
from .ifc_parser import ParseResult
from .numeric_utils import is_value_present, parse_numeric_with_unit

_REQ_COLS = ["global_id", "ifc_class", "name", "tag", "storey", "element_type"]


def _build_defect_records(
    df_slice: pd.DataFrame,
    attribute_path: str,
    is_invalid_mask: pd.Series,
    is_missing_mask: pd.Series,
) -> List[Dict[str, str]]:
    """Build QA/QC defect records cleanly using vectorized conversion (invalid text first, then empty)."""
    avail_cols = [c for c in _REQ_COLS if c in df_slice.columns]
    records: List[Dict[str, str]] = []

    if is_invalid_mask.any():
        inv_df = df_slice.loc[is_invalid_mask, avail_cols].fillna("").astype(str)
        for c in _REQ_COLS:
            if c not in inv_df.columns:
                inv_df[c] = ""
        raw_vals = df_slice.loc[is_invalid_mask, attribute_path].tolist()
        inv_recs = inv_df[_REQ_COLS].to_dict("records")
        for rec, rv in zip(inv_recs, raw_vals):
            rec["problem"] = f"Текст вместо числа: «{rv}»"
        records.extend(inv_recs)

    if is_missing_mask.any():
        miss_df = df_slice.loc[is_missing_mask, avail_cols].fillna("").astype(str)
        for c in _REQ_COLS:
            if c not in miss_df.columns:
                miss_df[c] = ""
        miss_recs = miss_df[_REQ_COLS].to_dict("records")
        for rec in miss_recs:
            rec["problem"] = "Отсутствует (пусто)"
        records.extend(miss_recs)

    return records


def calculate_aggregation(
    parse_result: ParseResult,
    attribute_path: str,
    grouping_mode: GroupingMode = GroupingMode.BY_CLASS,
    search_filter: str = "",
    only_present: bool = False,
    only_missing: bool = False,
    selected_classes: Optional[List[str]] = None,
    selected_storeys: Optional[List[str]] = None,
) -> AggregationSummary:
    """
    Compute overall summary and grouped pivot breakdown for a given attribute.
    """
    attr_meta = parse_result.attributes.get(attribute_path)
    if not attr_meta:
        attr_meta = AttributeMetadata(
            full_path=attribute_path,
            display_name=attribute_path.split(".")[-1],
            source="Свойство",
            pset_name=attribute_path.split(".")[0] if "." in attribute_path else None,
            data_type=DataType.TEXT,
        )

    df = parse_result.df

    if selected_classes:
        df = df[df["ifc_class"].isin(selected_classes)]
    if selected_storeys:
        df = df[df["storey"].isin(selected_storeys)]

    if attribute_path not in df.columns:
        df = df.copy()
        df[attribute_path] = None

    raw_series = df[attribute_path]
    is_numeric_attr = (attr_meta.data_type == DataType.NUMERIC)

    # Vector-friendly python pass (only 1 pass over raw_series)
    raw_list = raw_series.tolist()
    present_flags = [is_value_present(v) for v in raw_list]

    if is_numeric_attr:
        parsed_nums = [parse_numeric_with_unit(v)[0] if pres else None for v, pres in zip(raw_list, present_flags)]
        valid_flags = [num is not None for num in parsed_nums]
        missing_flags = [not pres for pres in present_flags]
        invalid_flags = [pres and (num is None) for pres, num in zip(present_flags, parsed_nums)]
    else:
        parsed_nums = [None] * len(raw_list)
        valid_flags = present_flags
        missing_flags = [not pres for pres in present_flags]
        invalid_flags = [False] * len(raw_list)

    s_valid = pd.Series(valid_flags, index=df.index, dtype=bool)
    s_missing = pd.Series(missing_flags, index=df.index, dtype=bool)
    s_invalid = pd.Series(invalid_flags, index=df.index, dtype=bool)
    s_nums = pd.Series(parsed_nums, index=df.index, dtype="float64")

    if only_present:
        mask = s_valid
        df = df[mask]
        s_valid = s_valid[mask]
        s_missing = s_missing[mask]
        s_invalid = s_invalid[mask]
        s_nums = s_nums[mask]
    elif only_missing:
        mask = ~s_valid
        df = df[mask]
        s_valid = s_valid[mask]
        s_missing = s_missing[mask]
        s_invalid = s_invalid[mask]
        s_nums = s_nums[mask]

    total_elements = len(df)
    present_count = int(s_valid.sum())
    missing_count = int(s_missing.sum())
    invalid_count = int(s_invalid.sum())
    defect_count = missing_count + invalid_count

    present_percent = round((present_count / total_elements * 100), 1) if total_elements > 0 else 0.0
    missing_percent = round((defect_count / total_elements * 100), 1) if total_elements > 0 else 0.0

    # Variant 2: Block math aggregation if ANY invalid text values exist in numeric attribute
    calculation_blocked = is_numeric_attr and (invalid_count > 0)

    total_sum: Optional[float] = None
    average: Optional[float] = None
    min_val: Optional[float] = None
    max_val: Optional[float] = None

    if is_numeric_attr and not calculation_blocked:
        valid_nums = s_nums.dropna()
        if len(valid_nums) > 0:
            total_sum = round(float(valid_nums.sum()), 4)
            average = round(float(valid_nums.mean()), 4)
            min_val = round(float(valid_nums.min()), 4)
            max_val = round(float(valid_nums.max()), 4)

    # Collect defect elements (invalid text first, then empty)
    missing_elements = _build_defect_records(df, attribute_path, s_invalid, s_missing)

    group_col_map = {
        GroupingMode.BY_CLASS: "ifc_class",
        GroupingMode.BY_STOREY: "storey",
        GroupingMode.BY_TYPE: "element_type",
    }

    rows: List[GroupSummaryRow] = []

    if grouping_mode == GroupingMode.NO_GROUPING:
        avail_cols = [c for c in _REQ_COLS if c in df.columns]
        rec_df = df[avail_cols].fillna("").astype(str)
        for c in _REQ_COLS:
            if c not in rec_df.columns:
                rec_df[c] = ""
        base_records = rec_df[_REQ_COLS].to_dict("records")

        search_low = search_filter.lower() if search_filter else ""
        for r, is_v, is_m, is_inv, num_v, raw_v in zip(
            base_records,
            s_valid.tolist(),
            s_missing.tolist(),
            s_invalid.tolist(),
            s_nums.tolist(),
            df[attribute_path].tolist(),
        ):
            g_name = f"{r.get('ifc_class', '')}: {r.get('name', '') or r.get('global_id', '')}"
            if search_low and search_low not in g_name.lower():
                continue

            val_num = None if (pd.isna(num_v) or is_inv) else round(float(num_v), 4)
            defect_list: List[Dict[str, str]] = []
            if not is_v:
                d_rec = dict(r)
                d_rec["problem"] = f"Текст вместо числа: «{raw_v}»" if is_inv else "Отсутствует (пусто)"
                defect_list.append(d_rec)

            rows.append(
                GroupSummaryRow(
                    group_name=g_name,
                    total_elements=1,
                    present_count=1 if is_v else 0,
                    present_percent=100.0 if is_v else 0.0,
                    missing_count=1 if is_m else 0,
                    missing_percent=0.0 if is_v else 100.0,
                    invalid_count=1 if is_inv else 0,
                    total_sum=val_num,
                    average=val_num,
                    min_value=val_num,
                    max_value=val_num,
                    unit=attr_meta.unit,
                    missing_elements=defect_list,
                )
            )
    else:
        group_col = group_col_map.get(grouping_mode, "ifc_class")

        # Attach helper boolean/numeric columns temporarily on lightweight index-aligned Series
        group_series = df[group_col].fillna("Не определено").replace("", "Не определено").astype(str)

        # Pre-group defect records once
        defects_by_group: Dict[str, List[Dict[str, str]]] = {}
        defect_mask = s_invalid | s_missing
        if defect_mask.any():
            for g_k, g_idx in group_series[defect_mask].groupby(group_series[defect_mask]).groups.items():
                defects_by_group[g_k] = _build_defect_records(
                    df.loc[g_idx],
                    attribute_path,
                    s_invalid.loc[g_idx],
                    s_missing.loc[g_idx],
                )

        search_low = search_filter.lower() if search_filter else ""
        grouped_indices = group_series.groupby(group_series).groups

        for g_name_str, g_idx in grouped_indices.items():
            if search_low and search_low not in g_name_str.lower():
                continue

            g_total = len(g_idx)
            g_present = int(s_valid.loc[g_idx].sum())
            g_missing = int(s_missing.loc[g_idx].sum())
            g_invalid = int(s_invalid.loc[g_idx].sum())
            g_defect = g_missing + g_invalid

            g_pres_pct = round((g_present / g_total * 100), 1) if g_total > 0 else 0.0
            g_miss_pct = round((g_defect / g_total * 100), 1) if g_total > 0 else 0.0

            g_sum = g_avg = g_min = g_max = None
            if is_numeric_attr and g_invalid == 0:
                g_nums = s_nums.loc[g_idx].dropna()
                if len(g_nums) > 0:
                    g_sum = round(float(g_nums.sum()), 4)
                    g_avg = round(float(g_nums.mean()), 4)
                    g_min = round(float(g_nums.min()), 4)
                    g_max = round(float(g_nums.max()), 4)

            rows.append(
                GroupSummaryRow(
                    group_name=g_name_str,
                    total_elements=g_total,
                    present_count=g_present,
                    present_percent=g_pres_pct,
                    missing_count=g_missing,
                    missing_percent=g_miss_pct,
                    invalid_count=g_invalid,
                    total_sum=g_sum,
                    average=g_avg,
                    min_value=g_min,
                    max_value=g_max,
                    unit=attr_meta.unit,
                    missing_elements=defects_by_group.get(g_name_str, []),
                )
            )

        rows.sort(key=lambda r: r.total_elements, reverse=True)

    return AggregationSummary(
        attribute=attr_meta,
        total_elements=total_elements,
        present_count=present_count,
        present_percent=present_percent,
        missing_count=missing_count,
        missing_percent=missing_percent,
        invalid_count=invalid_count,
        calculation_blocked=calculation_blocked,
        total_sum=total_sum,
        average=average,
        min_value=min_val,
        max_value=max_val,
        rows=rows,
        missing_elements=missing_elements,
    )
