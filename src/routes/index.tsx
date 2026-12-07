import { createFileRoute } from "@tanstack/react-router";
import { FileOrganizerApp } from "@/components/file-organizer";

export const Route = createFileRoute("/")({ component: Home });

function Home() {
  return <FileOrganizerApp />;
}
