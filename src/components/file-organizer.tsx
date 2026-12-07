import { useClassifyActions } from "./organizer/use-classify";
import { useFileActions } from "./organizer/use-files";
import { useOrganizerModel } from "./organizer/use-model";
import { OrganizerHeader, OrganizerTools } from "./organizer/chrome";
import { OrganizerDialog, OrganizerFooter, OrganizerList } from "./organizer/body";

export function FileOrganizerApp() {
  const model = useOrganizerModel();
  const classify = useClassifyActions(model);
  const fileActions = useFileActions(model, classify.targets, classify.applyGroups);
  const api = { ...model, ...classify, ...fileActions };
  return (
    <main className="min-h-screen bg-paper text-ink">
      <OrganizerHeader api={api} />
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:px-6">
        <OrganizerTools api={api} />
        <OrganizerList api={api} />
        <OrganizerFooter api={api} />
      </div>
      <OrganizerDialog api={api} />
    </main>
  );
}

