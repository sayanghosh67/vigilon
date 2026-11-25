"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import Link from "next/link";

const Scene = dynamic(() => import("./TwinScene"), {
  ssr: false,
  loading: () => <p className="p-6 text-white/70">Loading 3D geometry…</p>,
});

type Camera = {
  id: string;
  code: string;
  floor_id: string | null;
  active: boolean;
};
type Incident = {
  id: string;
  floor_id: string | null;
  label: string;
  status: string;
};
export type Property = {
  id: string;
  identifier: string;
  kind: string;
  floors: { id: string; label: string; building: string }[];
  cameras: Camera[];
  incidents: Incident[];
};
export type Level = {
  key: string;
  label: string;
  cameras: Camera[];
  incidents: Incident[];
};

export function TwinView({ properties }: { properties: Property[] }) {
  const [propertyId, setProperty] = useState(properties[0]?.id);
  const [selected, setSelected] = useState<string | null>(null);
  const [exploded, setExploded] = useState(false);
  const [show3d, setShow3d] = useState(true);
  const router = useRouter();
  useEffect(() => {
    const timer = window.setInterval(() => router.refresh(), 15000);
    return () => window.clearInterval(timer);
  }, [router]);
  const property =
    properties.find(({ id }) => id === propertyId) ?? properties[0];
  if (!property) return <p>No properties in your authorized scope.</p>;
  const floors = property.floors.length
    ? property.floors
    : [{ id: "ground", label: "Ground level", building: "" }];
  const levels = floors.map((floor): Level => ({
    key: floor.id,
    label: floor.building ? `${floor.building} / ${floor.label}` : floor.label,
    cameras: property.cameras.filter(
      (row) => (row.floor_id ?? "ground") === floor.id,
    ),
    incidents: property.incidents.filter(
      (row) => (row.floor_id ?? "ground") === floor.id,
    ),
  }));
  const level = levels.find(({ key }) => key === selected) ?? levels[0];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-4">
        <label>
          Property{" "}
          <select
            aria-label="Property"
            className="rounded bg-[#151B26] p-2"
            value={property.id}
            onChange={(e) => {
              setProperty(e.target.value);
              setSelected(null);
            }}
          >
            {properties.map((row) => (
              <option key={row.id} value={row.id}>
                {row.identifier}
              </option>
            ))}
          </select>
        </label>
        <label className="self-center">
          <input
            type="checkbox"
            checked={show3d}
            onChange={(e) => setShow3d(e.target.checked)}
          />{" "}
          Show WebGL view
        </label>
        {show3d && (
          <label className="self-center">
            <input
              type="checkbox"
              checked={exploded}
              onChange={(e) => setExploded(e.target.checked)}
            />{" "}
            Exploded view
          </label>
        )}
      </div>
      <p className="text-sm text-white/70">
        Schematic geometry. Sensor markers show registered floors. Incident data
        refreshes every 15 seconds.
      </p>
      <div className="grid gap-5 xl:grid-cols-[2fr_1fr]">
        {show3d && (
          <div className="h-[420px] rounded-2xl border border-white/15 bg-[#151B26]">
            <Scene
              levels={levels}
              selected={level.key}
              onSelect={setSelected}
              exploded={exploded}
            />
          </div>
        )}
        <div className="space-y-4">
          <div aria-label="Floors" className="grid gap-2">
            {levels.map((item) => (
              <button
                type="button"
                key={item.key}
                aria-pressed={item.key === level.key}
                onClick={() => setSelected(item.key)}
                className="rounded-md border border-white/20 px-3 py-2 text-left aria-pressed:border-[#36D6E7]"
              >
                {item.label}
                {item.incidents.length > 0 && (
                  <span className="ml-2 text-[#FF453A]">
                    {" "}
                    · {item.incidents.length} active
                  </span>
                )}
              </button>
            ))}
          </div>
          <h2 className="text-xl">{level.label}</h2>
          {level.cameras.length ? (
            <ul>
              {level.cameras.map((row) => (
                <li key={row.id}>
                  {row.code} · {row.active ? "Enabled" : "Disabled"}
                </li>
              ))}
            </ul>
          ) : (
            <p>No registered cameras on this level.</p>
          )}
          {level.incidents.length ? (
            <ul>
              {level.incidents.map((incident) => (
                <li className="text-[#FF453A]" key={incident.id}>
                  {incident.label.replaceAll("_", " ")} · {incident.status}
                </li>
              ))}
            </ul>
          ) : (
            <p>No active verified incidents on this level.</p>
          )}
          <Link
            className="text-[#36D6E7] underline"
            href="/incident-management"
          >
            Open incident management
          </Link>
        </div>
      </div>
    </div>
  );
}
