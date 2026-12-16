import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { NewRequestPage } from "./pages/NewRequestPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import { ScheduleExplorerPage } from "./pages/ScheduleExplorerPage";
import { TrackInfoPage } from "./pages/TrackInfoPage";
import { HistoryPage } from "./pages/HistoryPage";
import { SettingsPage } from "./pages/SettingsPage";

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/new-request" element={<NewRequestPage />} />
          <Route path="/recommendations" element={<RecommendationsPage />} />
          <Route path="/schedules" element={<ScheduleExplorerPage />} />
          <Route path="/tracks" element={<TrackInfoPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
};

export default App;
