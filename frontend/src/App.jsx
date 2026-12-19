import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardPage from "./pages/DashboardPage";
import EmergingSkillsPage from "./pages/EmergingSkillsPage";
import InterviewConfigPage from "./pages/InterviewConfigPage";
import InterviewResultsPage from "./pages/InterviewResultsPage";
import LandingPage from "./pages/LandingPage";
import LiveInterviewPage from "./pages/LiveInterviewPage";
import LoginPage from "./pages/LoginPage";
import PerformanceReportPage from "./pages/PerformanceReportPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import SkillPredictionPage from "./pages/SkillPredictionPage";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/skills" element={<EmergingSkillsPage />} />
          <Route path="/predictions" element={<SkillPredictionPage />} />
          <Route path="/interview/setup" element={<InterviewConfigPage />} />
          <Route path="/interview/:sessionId" element={<LiveInterviewPage />} />
          <Route path="/interview/:sessionId/results" element={<InterviewResultsPage />} />
          <Route path="/reports" element={<PerformanceReportPage />} />
          <Route path="/reports/:sessionId" element={<PerformanceReportPage />} />
          <Route path="/profile" element={<ProfilePage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

