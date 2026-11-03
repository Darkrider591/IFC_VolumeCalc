/**
 * Types and interfaces for IFC 3D Viewer & Volume Calculator.
 */
import * as THREE from 'three';

export interface PropertyValue {
  name: string;
  value: any;
  type?: string;
}

export interface PropertySet {
  name: string;
  properties: Record<string, any>;
}

export interface IFCElementData {
  expressID: number;
  guid: string;
  ifcClass: string;
  name: string;
  type?: string;
  psets: Record<string, Record<string, any>>;
  qtos: Record<string, Record<string, number>>;
  attributes: Record<string, any>; // Flattened property path -> value
}

export interface ModelMetadata {
  fileName: string;
  fileSizeBytes: number;
  fileSizeMB: number;
  schema: string;
  totalElements: number;
  totalTriangles: number;
  classes: string[];
}

export interface AttributeSummary {
  path: string;
  totalElements: number;
  presentCount: number;
  presentPercent: number;
  missingCount: number;
  missingPercent: number;
  numericCount: number;
  sum: number | null;
  mean: number | null;
  min: number | null;
  max: number | null;
  unit?: string;
  byCategory: Record<string, CategoryStat>;
  missingGuids: Set<string>;
  presentGuids: Set<string>;
}

export interface CategoryStat {
  ifcClass: string;
  total: number;
  present: number;
  missing: number;
  sum: number | null;
  values: (number | string)[];
}

export interface LoadedMeshInfo {
  expressID: number;
  guid: string;
  mesh: THREE.Mesh;
  originalColor: THREE.Color;
  originalOpacity: number;
  center: THREE.Vector3;
  bounds: THREE.Box3;
}
