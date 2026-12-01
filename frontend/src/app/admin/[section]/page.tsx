import PortalSectionPage from "../../components/portal-section-page";

export default async function AdminSectionPage({
  params,
}: Readonly<{ params: Promise<{ section: string }> }>) {
  const { section } = await params;
  return <PortalSectionPage key={section} role="admin" section={section} />;
}
