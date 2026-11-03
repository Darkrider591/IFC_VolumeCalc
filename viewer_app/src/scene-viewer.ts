/**
 * GPU-accelerated Three.js 3D Viewport.
 * Features: Orbit controls, hardware raycasting, neon selection halo,
 * defects coloring, camera presets, and 60 FPS rendering.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

export class SceneViewer {
  private container: HTMLElement;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private renderer: THREE.WebGLRenderer;
  private controls: OrbitControls;
  private raycaster: THREE.Raycaster;
  private mouse: THREE.Vector2;

  private currentModelGroup: THREE.Group | null = null;
  private meshesByGuid = new Map<string, THREE.Mesh>();
  private selectedMesh: THREE.Mesh | null = null;
  private selectionOutline: THREE.LineSegments | null = null;

  private isXRay = false;
  private showEdges = true;
  private edgesGroup = new THREE.Group();

  public onElementSelected?: (guid: string) => void;
  public onElementDeselected?: () => void;

  constructor(container: HTMLElement) {
    this.container = container;

    // 1. Scene setup
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0f172a); // Slate-900

    // 2. Camera setup
    const aspect = container.clientWidth / container.clientHeight || 1;
    this.camera = new THREE.PerspectiveCamera(45, aspect, 0.1, 50000);
    this.camera.position.set(30, 25, 40);

    // 3. WebGL Renderer with GPU acceleration
    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
      alpha: false,
    });
    this.renderer.setSize(container.clientWidth, container.clientHeight);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.1;
    container.appendChild(this.renderer.domElement);

    // 4. Controls
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.screenSpacePanning = true;
    this.controls.maxDistance = 100000;

    // 5. Lighting
    this.setupLights();

    // 6. Raycaster
    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2();

    // Events
    this.scene.add(this.edgesGroup);
    this.initEvents();

    // Start render loop
    this.animate();
  }

  private setupLights() {
    const ambient = new THREE.AmbientLight(0xffffff, 0.7);
    this.scene.add(ambient);

    const hemiLight = new THREE.HemisphereLight(0xddeeff, 0x202030, 0.5);
    this.scene.add(hemiLight);

    const dir1 = new THREE.DirectionalLight(0xffffff, 1.2);
    dir1.position.set(50, 80, 50);
    this.scene.add(dir1);

    const dir2 = new THREE.DirectionalLight(0xaaccff, 0.6);
    dir2.position.set(-50, -40, -50);
    this.scene.add(dir2);
  }

  private initEvents() {
    window.addEventListener('resize', this.onResize.bind(this));

    let isDragging = false;
    let downPos = { x: 0, y: 0 };

    this.renderer.domElement.addEventListener('pointerdown', (e) => {
      isDragging = false;
      downPos = { x: e.clientX, y: e.clientY };
    });

    this.renderer.domElement.addEventListener('pointermove', (e) => {
      if (Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y) > 4) {
        isDragging = true;
      }
    });

    this.renderer.domElement.addEventListener('pointerup', (e) => {
      if (!isDragging && e.button === 0) {
        this.handleClick(e);
      }
    });
  }

  private handleClick(event: MouseEvent) {
    if (!this.currentModelGroup) return;

    const rect = this.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.mouse, this.camera);
    const intersects = this.raycaster.intersectObjects(this.currentModelGroup.children, false);

    if (intersects.length > 0) {
      const hitMesh = intersects[0].object as THREE.Mesh;
      const guid = hitMesh.userData?.guid;
      if (guid) {
        this.selectMesh(hitMesh);
        this.onElementSelected?.(guid);
        return;
      }
    }

    this.clearSelection();
    this.onElementDeselected?.();
  }

  public setModel(modelGroup: THREE.Group, meshMap: Map<string, THREE.Mesh>) {
    if (this.currentModelGroup) {
      this.scene.remove(this.currentModelGroup);
    }
    this.clearSelection();
    this.edgesGroup.clear();

    this.currentModelGroup = modelGroup;
    this.meshesByGuid = meshMap;
    this.scene.add(modelGroup);

    this.fitCameraToModel();
  }

  public selectByGuid(guid: string, focusCamera = false) {
    const mesh = this.meshesByGuid.get(guid);
    if (mesh) {
      this.selectMesh(mesh);
      if (focusCamera) {
        this.focusOnMesh(mesh);
      }
    }
  }

  private selectMesh(mesh: THREE.Mesh) {
    this.clearSelection();
    this.selectedMesh = mesh;

    // Highlight color: Bright Cyan
    const mat = mesh.material as THREE.MeshStandardMaterial;
    if (mat) {
      mat.color.setHex(0x00e5ff);
      mat.emissive.setHex(0x005577);
      mat.opacity = 1.0;
    }

    // Yellow wireframe selection halo
    const wireGeom = new THREE.WireframeGeometry(mesh.geometry);
    this.selectionOutline = new THREE.LineSegments(
      wireGeom,
      new THREE.LineBasicMaterial({ color: 0xffff00, linewidth: 2 })
    );
    this.selectionOutline.position.copy(mesh.position);
    this.selectionOutline.rotation.copy(mesh.rotation);
    this.selectionOutline.scale.copy(mesh.scale);
    this.currentModelGroup?.add(this.selectionOutline);
  }

  public clearSelection() {
    if (this.selectedMesh) {
      const origColor = this.selectedMesh.userData?.originalColor;
      const origOpacity = this.selectedMesh.userData?.originalOpacity;
      const mat = this.selectedMesh.material as THREE.MeshStandardMaterial;

      if (mat && origColor) {
        mat.color.copy(origColor);
        mat.emissive.setHex(0x000000);
        mat.opacity = this.isXRay ? Math.min(origOpacity, 0.25) : origOpacity;
      }
      this.selectedMesh = null;
    }

    if (this.selectionOutline && this.currentModelGroup) {
      this.currentModelGroup.remove(this.selectionOutline);
      this.selectionOutline.geometry.dispose();
      this.selectionOutline = null;
    }
  }

  public focusOnMesh(mesh: THREE.Mesh) {
    const bbox = new THREE.Box3().setFromObject(mesh);
    const center = bbox.getCenter(new THREE.Vector3());
    const size = bbox.getSize(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z, 2);

    this.controls.target.copy(center);
    this.camera.position.set(center.x + maxDim * 2, center.y + maxDim * 1.5, center.z + maxDim * 2);
    this.controls.update();
  }

  public fitCameraToModel() {
    if (!this.currentModelGroup) return;

    const bbox = new THREE.Box3().setFromObject(this.currentModelGroup);
    const center = bbox.getCenter(new THREE.Vector3());
    const size = bbox.getSize(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z, 10);

    this.controls.target.set(0, 0, 0);
    this.camera.position.set(maxDim * 1.2, maxDim * 0.9, maxDim * 1.4);
    this.camera.lookAt(0, 0, 0);
    this.controls.update();
  }

  // Camera presets
  public viewIsometric() {
    this.fitCameraToModel();
  }

  public viewTop() {
    if (!this.currentModelGroup) return;
    const bbox = new THREE.Box3().setFromObject(this.currentModelGroup);
    const maxDim = Math.max(bbox.getSize(new THREE.Vector3()).x, bbox.getSize(new THREE.Vector3()).z, 10);
    this.camera.position.set(0, maxDim * 2, 0);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  public viewFront() {
    if (!this.currentModelGroup) return;
    const bbox = new THREE.Box3().setFromObject(this.currentModelGroup);
    const maxDim = Math.max(bbox.getSize(new THREE.Vector3()).x, bbox.getSize(new THREE.Vector3()).y, 10);
    this.camera.position.set(0, 0, maxDim * 2);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  public viewLeft() {
    if (!this.currentModelGroup) return;
    const bbox = new THREE.Box3().setFromObject(this.currentModelGroup);
    const maxDim = Math.max(bbox.getSize(new THREE.Vector3()).y, bbox.getSize(new THREE.Vector3()).z, 10);
    this.camera.position.set(-maxDim * 2, 0, 0);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  // Display toggles
  public toggleXRay(enabled: boolean) {
    this.isXRay = enabled;
    for (const mesh of this.meshesByGuid.values()) {
      if (mesh === this.selectedMesh) continue;
      const origOp = mesh.userData?.originalOpacity ?? 1.0;
      const mat = mesh.material as THREE.MeshStandardMaterial;
      if (mat) {
        mat.opacity = enabled ? Math.min(origOp, 0.25) : origOp;
        mat.transparent = true;
      }
    }
  }

  public highlightDefects(missingGuids: Set<string>, presentGuids: Set<string>) {
    for (const [guid, mesh] of this.meshesByGuid.entries()) {
      const mat = mesh.material as THREE.MeshStandardMaterial;
      if (!mat) continue;

      if (missingGuids.has(guid)) {
        // Bright Red for defect / missing attribute
        mat.color.setHex(0xef4444);
        mat.emissive.setHex(0x550000);
        mat.opacity = 1.0;
        mat.transparent = false;
      } else if (presentGuids.has(guid)) {
        // Soft muted transparent green
        mat.color.setHex(0x6ee7b7);
        mat.emissive.setHex(0x000000);
        mat.opacity = 0.25;
        mat.transparent = true;
      } else {
        const origColor = mesh.userData?.originalColor;
        const origOpacity = mesh.userData?.originalOpacity;
        if (origColor) mat.color.copy(origColor);
        mat.emissive.setHex(0x000000);
        mat.opacity = origOpacity;
      }
    }
  }

  public resetColors() {
    for (const mesh of this.meshesByGuid.values()) {
      const origColor = mesh.userData?.originalColor;
      const origOpacity = mesh.userData?.originalOpacity;
      const mat = mesh.material as THREE.MeshStandardMaterial;
      if (mat && origColor) {
        mat.color.copy(origColor);
        mat.emissive.setHex(0x000000);
        mat.opacity = origOpacity;
        mat.transparent = origOpacity < 1.0;
      }
    }
    if (this.selectedMesh) {
      this.selectMesh(this.selectedMesh);
    }
  }

  public isolate(guids: Set<string>) {
    for (const [guid, mesh] of this.meshesByGuid.entries()) {
      mesh.visible = guids.has(guid);
    }
  }

  public showAll() {
    for (const mesh of this.meshesByGuid.values()) {
      mesh.visible = true;
    }
  }

  private onResize() {
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;
    this.camera.aspect = width / height || 1;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
  }

  private animate() {
    requestAnimationFrame(this.animate.bind(this));
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  }
}
