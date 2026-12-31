import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import ComplaintDetail from "./pages/ComplaintDetail";
import LandingLogin from "./pages/LandingLogin";
import ManagerComplaints from "./pages/ManagerComplaints";
import ManagerDashboard from "./pages/ManagerDashboard";
import ManagerIntelligence from "./pages/ManagerIntelligence";
import ManagerPeople from "./pages/ManagerPeople";
import NewComplaint from "./pages/NewComplaint";
import ResidentDashboard from "./pages/ResidentDashboard";
import StaffDashboard from "./pages/StaffDashboard";

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  const dest =
    user.role === "manager" ? "/manager" : user.role === "resident" ? "/resident" : "/staff";
  return <Navigate to={dest} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRedirect />} />
      <Route path="/login" element={<LandingLogin />} />

      {/* Manager Routes */}
      <Route
        path="/manager"
        element={
          <ProtectedRoute roles={["manager"]}>
            <ManagerDashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/manager/complaints"
        element={
          <ProtectedRoute roles={["manager"]}>
            <ManagerComplaints />
          </ProtectedRoute>
        }
      />
      <Route
        path="/manager/intelligence"
        element={
          <ProtectedRoute roles={["manager"]}>
            <ManagerIntelligence />
          </ProtectedRoute>
        }
      />
      <Route
        path="/manager/people"
        element={
          <ProtectedRoute roles={["manager"]}>
            <ManagerPeople />
          </ProtectedRoute>
        }
      />

      {/* Resident Routes */}
      <Route
        path="/resident"
        element={
          <ProtectedRoute roles={["resident"]}>
            <ResidentDashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/resident/new"
        element={
          <ProtectedRoute roles={["resident"]}>
            <NewComplaint />
          </ProtectedRoute>
        }
      />

      {/* Staff Routes */}
      <Route
        path="/staff"
        element={
          <ProtectedRoute roles={["staff"]}>
            <StaffDashboard />
          </ProtectedRoute>
        }
      />

      {/* Shared Detail Route (server enforces strict role & ownership isolation) */}
      <Route
        path="/complaints/:id"
        element={
          <ProtectedRoute roles={["manager", "resident", "staff"]}>
            <ComplaintDetail />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  );
}
