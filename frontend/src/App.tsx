import { Routes, Route, Navigate } from "react-router-dom";
import { useAuth } from "./lib/auth";
import { Toaster } from "./lib/toast";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import Questions from "./pages/Questions";
import Generate from "./pages/Generate";
import Papers from "./pages/Papers";
import PaperDetail from "./pages/PaperDetail";
import Assignments from "./pages/Assignments";
import Classes from "./pages/Classes";
import Knowledge from "./pages/Knowledge";
import AnswerPaper from "./pages/AnswerPaper";
import WrongBook from "./pages/WrongBook";

function Protected({ children }: { children: JSX.Element }) {
  const { user, loading } = useAuth();
  if (loading)
    return (
      <div className="min-h-screen grid place-items-center text-muted">加载中…</div>
    );
  if (!user) return <Navigate to="/welcome" replace />;
  return children;
}

export default function App() {
  return (
    <>
    <Toaster />
    <Routes>
      <Route path="/welcome" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route path="/" element={<Dashboard />} />
        <Route path="/questions" element={<Questions />} />
        <Route path="/generate" element={<Generate />} />
        <Route path="/papers" element={<Papers />} />
        <Route path="/papers/:id" element={<PaperDetail />} />
        <Route path="/answer/:id" element={<AnswerPaper />} />
        <Route path="/wrong" element={<WrongBook />} />
        <Route path="/assignments" element={<Assignments />} />
        <Route path="/classes" element={<Classes />} />
        <Route path="/knowledge" element={<Navigate to="/knowledge/teaching" replace />} />
        <Route path="/knowledge/:docType" element={<Knowledge />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </>
  );
}
