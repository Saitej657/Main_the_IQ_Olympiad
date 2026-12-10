"use client";

import { useEffect, useState } from "react";
import { StatsSummary } from "../common/StatsSummary";
import { ClassPerformance } from "../common/ClassPerformance";
import { RegistrationChart } from "../common/RegistrationChart";
import { RecentActivity } from "../common/RecentActivity";
import { UpcomingExamsTable } from "../common/UpcomingExamsTable";
import {
  mockStatMetrics,
  mockSubjectMetrics,
  mockRegistrationStatus,
  mockActivityLogs,
  mockUpcomingExams,
} from "../../_data/mockData";
import {
  ActivityItem,
  RegistrationStatus,
  StatMetric,
  UpcomingExam,
} from "../../_types/dashboard";
import { getSchoolAdminDashboard } from "@/lib/api/services/school-admin.service";

export function DashboardPanel() {
  const [statMetrics, setStatMetrics] = useState<StatMetric[]>(mockStatMetrics);
  const [registrationStatus, setRegistrationStatus] = useState<RegistrationStatus>(
    mockRegistrationStatus
  );
  const [activities, setActivities] = useState<ActivityItem[]>(mockActivityLogs);
  const [upcomingExams, setUpcomingExams] = useState<UpcomingExam[]>(mockUpcomingExams);

  useEffect(() => {
    const controller = new AbortController();
    getSchoolAdminDashboard(controller.signal)
      .then((data) => {
        setStatMetrics([
          {
            ...mockStatMetrics[0],
            value: data.stats.totalStudents.toLocaleString(),
          },
          {
            ...mockStatMetrics[1],
            value: data.stats.registeredStudents.toLocaleString(),
            subtitle: `${data.stats.registeredPercentage}% registered`,
          },
          {
            ...mockStatMetrics[2],
            value: data.stats.pendingRegistrations.toLocaleString(),
          },
          {
            ...mockStatMetrics[3],
            value: data.stats.upcomingExamsCount.toLocaleString(),
          },
          {
            ...mockStatMetrics[4],
            value: data.stats.completedExamsCount.toLocaleString(),
          },
        ]);

        setRegistrationStatus(data.registrationStatus);
        setUpcomingExams(data.upcomingExams);
        setActivities(
          data.activities.map((act) => ({
            id: act.id,
            title: act.title,
            timestamp: act.createdAt
              ? new Date(act.createdAt).toLocaleDateString("en-GB")
              : "Just now",
            type: act.type,
            iconBgColor:
              act.type === "approval" || act.type === "results"
                ? "bg-emerald-100"
                : "bg-purple-100",
            iconColor:
              act.type === "approval" || act.type === "results"
                ? "text-emerald-600"
                : "text-purple-600",
          }))
        );
      })
      .catch(() => {
        // Keep zeroed defaults if request fails
      });

    return () => controller.abort();
  }, []);

  return (
    <div className="space-y-6 w-full">
      {/* 1. Top Stat Metrics Row */}
      <section>
        <StatsSummary metrics={statMetrics} />
      </section>

      {/* 2. Class & Subject Performance Section */}
      <section>
        <ClassPerformance metrics={mockSubjectMetrics} />
      </section>

      {/* 3. Middle Section: Registration Donut & Recent Activity */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <RegistrationChart data={registrationStatus} />
        <RecentActivity activities={activities} />
      </section>

      {/* 4. Upcoming Exams Data Table */}
      <section>
        <UpcomingExamsTable exams={upcomingExams} />
      </section>
    </div>
  );
}

export default DashboardPanel;
