import PortalSectionPage from "../../components/portal-section-page";

export default async function TeacherSectionPage({
  params,
}: Readonly<{ params: Promise<{ section: string }> }>) {
  const { section } = await params;
  return <PortalSectionPage key={section} role="teacher" section={section} />;
}
