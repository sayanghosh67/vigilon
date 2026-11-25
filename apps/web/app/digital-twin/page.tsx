import { Issue, Shell } from "@/components/workspace/Shell";
import { TwinView, type Property } from "@/components/workspace/TwinView";
import { backend } from "@/lib/workspace";

export default async function DigitalTwin() {
  const { data, error } = await backend<Property[]>("/api/v1/workspace/twin");
  return (
    <Shell title="Digital Twin">
      {error && <Issue message={error} />}
      {data && <TwinView properties={data} />}
    </Shell>
  );
}
