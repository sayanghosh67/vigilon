import { getApiStatus } from "./health";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { VigilonExperience } from "@/components/sections/VigilonExperience";

export const dynamic = "force-dynamic";

export default async function Home() {
  const status = await getApiStatus(
    process.env.API_BASE_URL ?? "http://127.0.0.1:8000",
  );

  return (
    <>
      <Navbar apiStatus={status} />
      <main>
        <VigilonExperience apiStatus={status} />
      </main>
      <Footer />
    </>
  );
}
