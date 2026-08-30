import { CroxAppShell } from "@/components/app/crox-app-shell";
import {
  IssueRoomRightRailSkeleton,
  IssueRoomSkeleton,
} from "@/components/app/loading-skeletons";

export default function Loading() {
  return (
    <CroxAppShell rightRail={<IssueRoomRightRailSkeleton />}>
      <IssueRoomSkeleton />
    </CroxAppShell>
  );
}
