import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { CompanyProvider } from "./hooks/useActiveCompany";
import { AppLayout } from "./layouts/AppLayout";
import { LandingPage } from "./pages/LandingPage";
import { CompanySetupPage } from "./pages/CompanySetupPage";
import { CompanyResearchPage } from "./pages/CompanyResearchPage";
import { FounderInterviewPage } from "./pages/FounderInterviewPage";
import { CompanyProfilePage } from "./pages/CompanyProfilePage";
import { SignalStackPage } from "./pages/SignalStackPage";
import { SourceManagerPage } from "./pages/SourceManagerPage";
import { IntelligenceFeedPage } from "./pages/IntelligenceFeedPage";
import { CompetitorIntelligencePage } from "./pages/CompetitorIntelligencePage";
import { MondayBriefPage } from "./pages/MondayBriefPage";
import { InternalUploadPage } from "./pages/InternalUploadPage";
import { AnalyticsDashboardPage } from "./pages/AnalyticsDashboardPage";
import { AutomationPage } from "./pages/AutomationPage";
import { SettingsPage } from "./pages/SettingsPage";

export default function App() {
  return (
    <CompanyProvider>
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/setup" element={<CompanySetupPage />} />
            <Route path="/research" element={<CompanyResearchPage />} />
            <Route path="/interview" element={<FounderInterviewPage />} />
            <Route path="/profile" element={<CompanyProfilePage />} />
            <Route path="/signal-stack" element={<SignalStackPage />} />
            <Route path="/sources" element={<SourceManagerPage />} />
            <Route path="/feed" element={<IntelligenceFeedPage />} />
            <Route path="/competitors" element={<CompetitorIntelligencePage />} />
            <Route path="/briefs" element={<MondayBriefPage />} />
            <Route path="/internal" element={<InternalUploadPage />} />
            <Route path="/analytics" element={<AnalyticsDashboardPage />} />
            <Route path="/automation" element={<AutomationPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </CompanyProvider>
  );
}
