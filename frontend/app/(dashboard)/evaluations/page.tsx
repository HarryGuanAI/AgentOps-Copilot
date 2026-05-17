import {
  getDatasetCases,
  getDatasets,
  getEvaluationCaseResults,
  getEvaluationJob,
  getEvaluationJobs
} from "@/lib/api/evaluations";
import { EvaluationsPage } from "@/features/evaluations/evaluations-page";
import { getReports } from "@/lib/api/reports";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default async function Page() {
  const demoModeEnabled = isDemoModeEnabled();
  const [datasets, jobs, reports] = await Promise.all([
    getDatasets({ includeDemo: demoModeEnabled }),
    getEvaluationJobs({ includeDemo: demoModeEnabled }),
    getReports({ includeDemo: demoModeEnabled })
  ]);
  const selectedDatasetId = demoModeEnabled
    ? datasets.items.find((item) => item.id === "demo_dataset_travel_reimbursement_rag")?.id ?? datasets.items[0]?.id
    : datasets.items[0]?.id;
  const selectedJobId = demoModeEnabled
    ? jobs.items.find((item) => item.id === "demo_job_rag_v1_travel")?.id ?? jobs.items[0]?.id
    : jobs.items[0]?.id;

  const [cases, selectedJob, caseResults] = await Promise.all([
    selectedDatasetId ? getDatasetCases(selectedDatasetId) : Promise.resolve({ items: [], total: 0, page: 1, page_size: 20 }),
    selectedJobId ? getEvaluationJob(selectedJobId) : Promise.resolve(null),
    selectedJobId ? getEvaluationCaseResults(selectedJobId) : Promise.resolve({ items: [], total: 0, page: 1, page_size: 20 })
  ]);

  return (
    <EvaluationsPage
      datasets={datasets.items}
      cases={cases.items}
      jobs={jobs.items}
      selectedJob={selectedJob}
      caseResults={caseResults.items}
      reports={reports.items}
    />
  );
}
