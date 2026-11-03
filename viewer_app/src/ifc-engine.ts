/**
 * Ultra-fast IFC Parser and 3D Geometry Loader using web-ifc C++ WebAssembly.
 * Extracts geometry buffers and full property sets 100% offline at native speed.
 */
import * as THREE from 'three';
import * as WebIFC from 'web-ifc';
import { IFCElementData, ModelMetadata } from './types';

export const CATEGORY_COLORS: Record<string, { color: number; opacity: number }> = {
  IfcWall: { color: 0xc8c8cc, opacity: 1.0 },
  IfcWallStandardCase: { color: 0xc8c8cc, opacity: 1.0 },
  IfcSlab: { color: 0xb5b2ae, opacity: 1.0 },
  IfcRoof: { color: 0x996152, opacity: 1.0 },
  IfcBeam: { color: 0x5184b2, opacity: 1.0 },
  IfcColumn: { color: 0x477aa6, opacity: 1.0 },
  IfcMember: { color: 0x668099, opacity: 1.0 },
  IfcPlate: { color: 0x808c99, opacity: 1.0 },
  IfcWindow: { color: 0xa6d1f2, opacity: 0.5 },
  IfcDoor: { color: 0x9e6b47, opacity: 1.0 },
  IfcStair: { color: 0x8c8c94, opacity: 1.0 },
  IfcRailing: { color: 0x73737a, opacity: 1.0 },
  IfcCovering: { color: 0xd9d9d1, opacity: 1.0 },
  IfcCurtainWall: { color: 0xb2d9f2, opacity: 0.5 },
  IfcPipeSegment: { color: 0x4db2bf, opacity: 1.0 },
  IfcFlowFitting: { color: 0x40a6b2, opacity: 1.0 },
  IfcDuctSegment: { color: 0xb8bfc7, opacity: 1.0 },
  IfcBuildingElementProxy: { color: 0xa6adb8, opacity: 1.0 },
  IfcSpace: { color: 0xd9ebff, opacity: 0.2 },
};

export class IFCEngine {
  private ifcApi: WebIFC.IfcAPI;
  private isInitialized = false;

  constructor() {
    this.ifcApi = new WebIFC.IfcAPI();
  }

  async init(wasmPath = './wasm/') {
    if (this.isInitialized) return;
    this.ifcApi.SetWasmPath(wasmPath);
    await this.ifcApi.Init();
    this.isInitialized = true;
  }

  async loadModel(
    buffer: Uint8Array,
    fileName: string,
    onProgress?: (percent: number, msg: string) => void
  ) {
    if (!this.isInitialized) {
      await this.init();
    }

    onProgress?.(10, 'Открытие модели в C++ WebAssembly...');
    const modelID = this.ifcApi.OpenModel(buffer);

    onProgress?.(25, 'Чтение свойств, наборов параметров и связей...');
    const elementProps = this.extractProperties(modelID);

    onProgress?.(45, 'Генерация аппаратной 3D геометрии...');
    const { modelGroup, meshMap, totalTriangles } = this.extractGeometry(modelID, elementProps, (p, m) => {
      onProgress?.(45 + Math.floor(p * 0.45), m);
    });

    onProgress?.(95, 'Финализация сцены...');
    const schema = this.ifcApi.GetModelSchema(modelID) || 'IFC';

    const classesSet = new Set<string>();
    for (const elem of elementProps.values()) {
      if (elem.ifcClass) classesSet.add(elem.ifcClass);
    }

    const metadata: ModelMetadata = {
      fileName,
      fileSizeBytes: buffer.byteLength,
      fileSizeMB: Math.round((buffer.byteLength / (1024 * 1024)) * 100) / 100,
      schema,
      totalElements: elementProps.size,
      totalTriangles,
      classes: Array.from(classesSet).sort(),
    };

    this.ifcApi.CloseModel(modelID);
    onProgress?.(100, 'Готово!');

    return {
      modelGroup,
      elementsMap: elementProps,
      meshMap,
      metadata,
    };
  }

  private extractProperties(modelID: number): Map<number, IFCElementData> {
    const elementsMap = new Map<number, IFCElementData>();

    // 1. Collect all property sets and element quantities into memory
    const psetCache = new Map<number, { name: string; props: Record<string, any> }>();

    const psetIDs = this.ifcApi.GetLineIDsWithType(modelID, WebIFC.IFCPROPERTYSET);
    for (let i = 0; i < psetIDs.size(); i++) {
      const id = psetIDs.get(i);
      try {
        const pset = this.ifcApi.GetLine(modelID, id);
        const psetName = pset.Name?.value || 'PropertySet';
        const props: Record<string, any> = {};

        if (Array.isArray(pset.HasProperties)) {
          for (const propRef of pset.HasProperties) {
            try {
              const prop = this.ifcApi.GetLine(modelID, propRef.value);
              const propName = prop.Name?.value;
              let val = prop.NominalValue?.value;
              if (val !== undefined && val !== null && propName) {
                if (typeof val === 'number') {
                  val = Math.round(val * 10000) / 10000;
                }
                props[propName] = val;
              }
            } catch {}
          }
        }
        psetCache.set(id, { name: psetName, props });
      } catch {}
    }

    // Element quantities
    const qtoIDs = this.ifcApi.GetLineIDsWithType(modelID, WebIFC.IFCELEMENTQUANTITY);
    for (let i = 0; i < qtoIDs.size(); i++) {
      const id = qtoIDs.get(i);
      try {
        const qto = this.ifcApi.GetLine(modelID, id);
        const qtoName = qto.Name?.value || 'Quantities';
        const props: Record<string, any> = {};

        if (Array.isArray(qto.Quantities)) {
          for (const qRef of qto.Quantities) {
            try {
              const q = this.ifcApi.GetLine(modelID, qRef.value);
              const qName = q.Name?.value;
              // Quantities can have LengthValue, AreaValue, VolumeValue, WeightValue, CountValue
              const val =
                q.LengthValue?.value ??
                q.AreaValue?.value ??
                q.VolumeValue?.value ??
                q.WeightValue?.value ??
                q.CountValue?.value;

              if (val !== undefined && val !== null && qName) {
                props[qName] = Math.round(Number(val) * 10000) / 10000;
              }
            } catch {}
          }
        }
        psetCache.set(id, { name: qtoName, props });
      } catch {}
    }

    // 2. Link properties to elements via IfcRelDefinesByProperties
    const relProps = this.ifcApi.GetLineIDsWithType(modelID, WebIFC.IFCRELDEFINESBYPROPERTIES);
    for (let i = 0; i < relProps.size(); i++) {
      const relId = relProps.get(i);
      try {
        const rel = this.ifcApi.GetLine(modelID, relId);
        const psetDef = psetCache.get(rel.RelatingPropertyDefinition?.value);
        if (!psetDef || !Array.isArray(rel.RelatedObjects)) continue;

        for (const objRef of rel.RelatedObjects) {
          const elemId = objRef.value;
          let elem = elementsMap.get(elemId);
          if (!elem) {
            try {
              const raw = this.ifcApi.GetLine(modelID, elemId);
              elem = {
                expressID: elemId,
                guid: raw.GlobalId?.value || String(elemId),
                ifcClass: raw.__proto__?.constructor?.name || 'IfcProduct',
                name: raw.Name?.value || '',
                psets: {},
                qtos: {},
                attributes: {},
              };
              // Add standard direct attributes
              if (elem.name) elem.attributes['Name'] = elem.name;
              elem.attributes['GlobalId'] = elem.guid;
              elem.attributes['Class'] = elem.ifcClass;

              elementsMap.set(elemId, elem);
            } catch {
              continue;
            }
          }

          // Add pset
          if (!elem.psets[psetDef.name]) {
            elem.psets[psetDef.name] = {};
          }
          Object.assign(elem.psets[psetDef.name], psetDef.props);

          // Flatten into searchable attributes
          for (const [k, v] of Object.entries(psetDef.props)) {
            elem.attributes[`${psetDef.name}.${k}`] = v;
            // Also store common shorthand if unique
            if (!(k in elem.attributes)) {
              elem.attributes[k] = v;
            }
          }
        }
      } catch {}
    }

    // 3. Resolve element types via IfcRelDefinesByType
    try {
      const relTypes = this.ifcApi.GetLineIDsWithType(modelID, WebIFC.IFCRELDEFINESBYTYPE);
      for (let i = 0; i < relTypes.size(); i++) {
        const rel = this.ifcApi.GetLine(modelID, relTypes.get(i));
        const typeObj = this.ifcApi.GetLine(modelID, rel.RelatingType?.value);
        const typeName = typeObj?.Name?.value || typeObj?.__proto__?.constructor?.name || '';

        if (Array.isArray(rel.RelatedObjects) && typeName) {
          for (const objRef of rel.RelatedObjects) {
            const elem = elementsMap.get(objRef.value);
            if (elem) {
              elem.type = typeName;
              elem.attributes['Type'] = typeName;
            }
          }
        }
      }
    } catch {}

    return elementsMap;
  }

  private extractGeometry(
    modelID: number,
    elementsMap: Map<number, IFCElementData>,
    onProgress?: (percent: number, msg: string) => void
  ) {
    const modelGroup = new THREE.Group();
    const meshMap = new Map<string, THREE.Mesh>();
    let totalTriangles = 0;

    const materialsCache = new Map<string, THREE.Material>();

    const getMaterial = (colorHex: number, opacity: number) => {
      const key = `${colorHex}_${opacity}`;
      let mat = materialsCache.get(key);
      if (!mat) {
        mat = new THREE.MeshStandardMaterial({
          color: colorHex,
          roughness: 0.45,
          metalness: 0.15,
          transparent: opacity < 1.0,
          opacity: opacity,
          side: THREE.DoubleSide,
        });
        materialsCache.set(key, mat);
      }
      return mat;
    };

    let processedCount = 0;

    this.ifcApi.StreamAllMeshes(modelID, (flatMesh) => {
      processedCount++;
      if (processedCount % 100 === 0) {
        onProgress?.(processedCount / 10, `Сборка 3D полигонов: элемент #${processedCount}...`);
      }

      const expressID = flatMesh.expressID;
      let elemData = elementsMap.get(expressID);

      if (!elemData) {
        try {
          const raw = this.ifcApi.GetLine(modelID, expressID);
          elemData = {
            expressID,
            guid: raw.GlobalId?.value || String(expressID),
            ifcClass: raw.__proto__?.constructor?.name || 'IfcProduct',
            name: raw.Name?.value || '',
            psets: {},
            qtos: {},
            attributes: {},
          };
          elementsMap.set(expressID, elemData);
        } catch {
          elemData = {
            expressID,
            guid: String(expressID),
            ifcClass: 'IfcProduct',
            name: '',
            psets: {},
            qtos: {},
            attributes: {},
          };
        }
      }

      const numGeoms = flatMesh.geometries.size();
      for (let g = 0; g < numGeoms; g++) {
        const placedGeom = flatMesh.geometries.get(g);
        const geomData = this.ifcApi.GetGeometry(modelID, placedGeom.geometryExpressID);

        const verts = this.ifcApi.GetVertexArray(geomData.GetVertexData(), geomData.GetVertexDataSize());
        const indices = this.ifcApi.GetIndexArray(geomData.GetIndexData(), geomData.GetIndexDataSize());

        if (verts.length < 18 || indices.length < 3) continue;

        const numVerts = verts.length / 6;
        const positions = new Float32Array(numVerts * 3);
        const normals = new Float32Array(numVerts * 3);

        for (let i = 0; i < numVerts; i++) {
          positions[i * 3] = verts[i * 6];
          positions[i * 3 + 1] = verts[i * 6 + 1];
          positions[i * 3 + 2] = verts[i * 6 + 2];

          normals[i * 3] = verts[i * 6 + 3];
          normals[i * 3 + 1] = verts[i * 6 + 4];
          normals[i * 3 + 2] = verts[i * 6 + 5];
        }

        const bufferGeom = new THREE.BufferGeometry();
        bufferGeom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        bufferGeom.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
        bufferGeom.setIndex(new THREE.BufferAttribute(indices, 1));

        // Apply matrix transform
        const transformMatrix = new THREE.Matrix4().fromArray(placedGeom.flatTransformation);
        bufferGeom.applyMatrix4(transformMatrix);

        // Resolve material color
        const cat = CATEGORY_COLORS[elemData.ifcClass] || { color: 0x94a3b8, opacity: 1.0 };
        let colorHex = cat.color;
        let opacity = cat.opacity;

        if (placedGeom.color && (placedGeom.color.x > 0 || placedGeom.color.y > 0 || placedGeom.color.z > 0)) {
          const r = Math.min(255, Math.floor(placedGeom.color.x * 255));
          const g = Math.min(255, Math.floor(placedGeom.color.y * 255));
          const b = Math.min(255, Math.floor(placedGeom.color.z * 255));
          colorHex = (r << 16) | (g << 8) | b;
          if (placedGeom.color.w !== undefined) {
            opacity = Math.max(0.1, Math.min(1.0, placedGeom.color.w));
          }
        }

        const material = getMaterial(colorHex, opacity);
        const mesh = new THREE.Mesh(bufferGeom, material);

        mesh.userData = {
          expressID,
          guid: elemData.guid,
          ifcClass: elemData.ifcClass,
          name: elemData.name,
          type: elemData.type,
          originalColor: new THREE.Color(colorHex),
          originalOpacity: opacity,
        };

        modelGroup.add(mesh);
        meshMap.set(elemData.guid, mesh);
        totalTriangles += indices.length / 3;
      }
    });

    // Center entire model to (0, 0, 0)
    const bbox = new THREE.Box3().setFromObject(modelGroup);
    const center = bbox.getCenter(new THREE.Vector3());
    modelGroup.position.set(-center.x, -center.y, -center.z);

    return { modelGroup, meshMap, totalTriangles };
  }
}
