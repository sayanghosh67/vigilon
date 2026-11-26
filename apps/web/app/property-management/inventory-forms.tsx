"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";

export type Inventory = {
  property: { id: string; identifier: string; kind: "house" | "apartment" };
  buildings: { id: string; name: string }[];
  floors: { id: string; building_id: string; label: string }[];
  apartments: { id: string; floor_id: string; flat_number: string }[];
};

const field = "w-full rounded bg-[#151B26] p-2";
const button =
  "rounded bg-[#36D6E7] px-3 py-2 text-[#080A0F] disabled:opacity-50";

export function InventoryForms({ inventory }: { inventory?: Inventory }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  async function create(
    event: FormEvent<HTMLFormElement>,
    path: string,
    description: string,
  ) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    setPending(true);
    setStatus("");
    setError("");
    try {
      const { csrf_token } = await authRequest<{ csrf_token: string }>("me");
      const response = await fetch(`/api/workspace/${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrf_token,
        },
        body: JSON.stringify(data),
      });
      const result = await response.json().catch(() => null);
      if (!response.ok)
        throw new Error(
          typeof result?.detail === "string"
            ? result.detail
            : "Check the form values and try again.",
        );
      form.reset();
      setStatus(`${description} added.`);
      router.refresh();
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : "The operation failed.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="space-y-6">
      {status && <p role="status">{status}</p>}
      {error && (
        <p role="alert" className="text-red-300">
          {error}
        </p>
      )}
      <form
        method="post"
        className="space-y-3 rounded-xl border border-white/15 p-4"
        onSubmit={(event) => create(event, "properties", "Property")}
      >
        <h2 className="text-xl font-semibold">Add property</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <label>
            Property identifier
            <input
              className={field}
              name="identifier"
              required
              minLength={3}
              maxLength={64}
              pattern="[a-z0-9][a-z0-9_\x2d]*"
            />
          </label>
          <label>
            Address
            <input className={field} name="address" required maxLength={300} />
          </label>
          <label>
            Jurisdiction
            <input
              className={field}
              name="jurisdiction"
              required
              maxLength={100}
            />
          </label>
          <label>
            Property type
            <select className={field} name="kind">
              <option value="apartment">Apartment</option>
              <option value="house">House</option>
            </select>
          </label>
        </div>
        <button className={button} disabled={pending}>
          Add property
        </button>
      </form>
      {inventory && (
        <section className="space-y-4 rounded-xl border border-white/15 p-4">
          <h2 className="text-xl font-semibold">
            {inventory.property.identifier}
          </h2>
          {inventory.property.kind === "house" ? (
            <p>Independent house</p>
          ) : (
            <>
              <form
                method="post"
                className="flex flex-wrap items-end gap-3"
                onSubmit={(event) =>
                  create(
                    event,
                    `properties/${inventory.property.id}/buildings`,
                    "Building",
                  )
                }
              >
                <label>
                  Building name
                  <input
                    className={field}
                    name="name"
                    required
                    maxLength={100}
                  />
                </label>
                <button className={button} disabled={pending}>
                  Add building
                </button>
              </form>
              {inventory.buildings.map((building) => (
                <section
                  key={building.id}
                  className="space-y-3 border-t border-white/15 pt-4"
                >
                  <h3 className="text-lg font-semibold">{building.name}</h3>
                  <form
                    method="post"
                    className="flex flex-wrap items-end gap-3"
                    onSubmit={(event) =>
                      create(event, `buildings/${building.id}/floors`, "Floor")
                    }
                  >
                    <label>
                      Floor label
                      <input
                        className={field}
                        name="label"
                        required
                        maxLength={40}
                      />
                    </label>
                    <button className={button} disabled={pending}>
                      Add floor
                    </button>
                  </form>
                  {inventory.floors
                    .filter((floor) => floor.building_id === building.id)
                    .map((floor) => (
                      <div
                        key={floor.id}
                        className="ml-4 space-y-2 border-l border-white/15 pl-4"
                      >
                        <h4 className="font-semibold">Floor {floor.label}</h4>
                        <ul className="flex flex-wrap gap-2 text-white/75">
                          {inventory.apartments
                            .filter((flat) => flat.floor_id === floor.id)
                            .map((flat) => (
                              <li key={flat.id}>Flat {flat.flat_number}</li>
                            ))}
                        </ul>
                        <form
                          method="post"
                          className="flex flex-wrap items-end gap-3"
                          onSubmit={(event) =>
                            create(
                              event,
                              `floors/${floor.id}/apartments`,
                              "Apartment",
                            )
                          }
                        >
                          <label>
                            Flat number
                            <input
                              className={field}
                              name="flat_number"
                              required
                              maxLength={40}
                            />
                          </label>
                          <button className={button} disabled={pending}>
                            Add apartment
                          </button>
                        </form>
                      </div>
                    ))}
                </section>
              ))}
            </>
          )}
        </section>
      )}
    </div>
  );
}
