import {
  getDatasetCases,
  getDatasets,
  getEvaluationCaseResults,
  getEvaluationJob,
  getEvaluationJobs
} from "@/lib/api/evaluations";
import { getAgents } from "@/lib/api/agents";
import { EvaluationsPage } from "@/features/evaluations/evaluations-page";
import { getReports } from "@/lib/api/reports";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default async function Page({
  searchParams
}: {
  searchParams?: {
    dataset_id?: string;
    job_id?: string;
    report_id?: string;
  };
}) {
  const demoModeEnabled = isDemoModeEnabled();
  const [datasets, jobs, reports, agents] = await Promise.all([
    getDatasets({ includeDemo: demoModeEnabled }),
    getEvaluationJobs({ includeDemo: demoModeEnabled }),
    getReports({ includeDemo: demoModeEnabled }),
    getAgents({ includeDemo: demoModeEnabled })
  ]);
  const selectedDatasetId =
    datasets.items.find((item) => item.id === searchParams?.dataset_id)?.id ??
    (demoModeEnabled
      ? datasets.items.find((item) => item.id === "demo_dataset_travel_reimbursement_rag")?.id ?? datasets.items[0]?.id
      : datasets.items[0]?.id);
  const selectedJobId =
    jobs.items.find((item) => item.id === searchParams?.job_id)?.id ??
    (demoModeEnabled
      ? jobs.items.find((item) => item.id === "demo_job_rag_v1_travel")?.id ?? jobs.items[0]?.id
      : jobs.items[0]?.id);
  const selectedReport = reports.items.find((item) => item.id === searchParams?.report_id) ?? reports.items[0] ?? null;

  const [cases, selectedJob, caseResults] = await Promise.all([
    selectedDatasetId ? getDatasetCases(selectedDatasetId) : Promise.resolve({ items: [], total: 0, page: 1, page_size: 20 }),
    selectedJobId ? getEvaluationJob(selectedJobId) : Promise.resolve(null),
    selectedJobId ? getEvaluationCaseResults(selectedJobId) : Promise.resolve({ items: [], total: 0, page: 1, page_size: 20 })
  ]);

  return (
    <EvaluationsPage
      datasets={datasets.items}
      cases={cases.items}
      selectedDatasetId={selectedDatasetId}
      jobs={jobs.items}
      selectedJob={selectedJob}
      caseResults={caseResults.items}
      reports={reports.items}
      selectedReport={selectedReport}
      agents={agents.items}
    />
  );
}
