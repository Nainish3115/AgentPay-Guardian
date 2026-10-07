import Sidebar from "@/components/layout/Sidebar";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen" style={{ background: "#050810" }}>
      <Sidebar />
      <main className="flex-1 pl-56 min-h-screen">
        {children}
      </main>
    </div>
  );
}
