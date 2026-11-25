"use client";

import { OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import type { Level } from "./TwinView";

export default function TwinScene({
  levels,
  selected,
  onSelect,
  exploded,
}: {
  levels: Level[];
  selected: string | null;
  onSelect: (key: string) => void;
  exploded: boolean;
}) {
  const spacing = exploded ? 1.35 : 0.65;
  const centre = Math.max(0, ((levels.length - 1) * spacing) / 2);
  return (
    <Canvas
      frameloop="demand"
      dpr={[1, 1.5]}
      camera={{ position: [5 + centre, 4 + centre, 6 + centre], fov: 45 }}
      fallback={
        <p className="p-6">WebGL unavailable. Select a floor in the list.</p>
      }
    >
      <ambientLight intensity={1.3} />
      <directionalLight intensity={2.0} position={[4, 8, 4]} />
      <OrbitControls target={[0, centre, 0]} maxPolarAngle={Math.PI * 0.48} />
      {levels.map((level, i) => (
        <group key={level.key} position={[0, i * spacing, 0]}>
          <mesh
            onClick={(event) => {
              event.stopPropagation();
              onSelect(level.key);
            }}
          >
            <boxGeometry args={[4, 0.46, 3]} />
            <meshStandardMaterial
              color={
                level.incidents.length
                  ? "#FF453A"
                  : selected === level.key
                    ? "#36D6E7"
                    : "#293750"
              }
              transparent
              opacity={0.82}
            />
          </mesh>
          {level.cameras.slice(0, 18).map((camera, j) => (
            <mesh
              key={camera.id}
              position={[-1.65 + (j % 6) * 0.62, 0.34, -1 + Math.floor(j / 6)]}
              onClick={(event) => {
                event.stopPropagation();
                onSelect(level.key);
              }}
            >
              <sphereGeometry args={[0.1, 8, 8]} />
              <meshStandardMaterial
                color={camera.active ? "#34D399" : "#F5F5F7"}
              />
            </mesh>
          ))}
        </group>
      ))}
    </Canvas>
  );
}
