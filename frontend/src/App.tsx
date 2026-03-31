import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { CircularProgress, Box } from "@mui/material";
import { ThemeModeProvider } from "./hooks/useThemeMode";
import { AuthProvider } from "./hooks/useAuth";
import { NotificationProvider } from "./hooks/useNotification";
import ProtectedRoute from "./components/ProtectedRoute";
import Layout from "./components/Layout";

const LoginPage = lazy(() => import("./pages/LoginPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const CollectionPage = lazy(() => import("./pages/CollectionPage"));
const ProcessingPage = lazy(() => import("./pages/ProcessingPage"));
const OutputPage = lazy(() => import("./pages/OutputPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));
const PromptPage = lazy(() => import("./pages/PromptPage"));
const CollectionCreatePage = lazy(() => import("./pages/CollectionCreatePage"));
const CollectionDetailPage = lazy(() => import("./pages/CollectionDetailPage"));
const ProcessingDetailPage = lazy(() => import("./pages/ProcessingDetailPage"));
const OutputDetailPage = lazy(() => import("./pages/OutputDetailPage"));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30_000,
    },
  },
});

function PageLoader() {
  return (
    <Box sx={{ display: "flex", justifyContent: "center", py: 8 }}>
      <CircularProgress />
    </Box>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeModeProvider>
        <BrowserRouter>
          <AuthProvider>
            <NotificationProvider>
              <Suspense fallback={<PageLoader />}>
                <Routes>
                  <Route path="/login" element={<LoginPage />} />
                  <Route
                    element={
                      <ProtectedRoute>
                        <Layout />
                      </ProtectedRoute>
                    }
                  >
                    <Route path="/" element={<DashboardPage />} />
                    <Route path="/collection" element={<CollectionPage />} />
                    <Route path="/collection/new" element={<CollectionCreatePage />} />
                    <Route path="/collection/:id" element={<CollectionDetailPage />} />
                    <Route path="/processing" element={<ProcessingPage />} />
                    <Route path="/processing/:id" element={<ProcessingDetailPage />} />
                    <Route path="/output" element={<OutputPage />} />
                    <Route path="/output/:id" element={<OutputDetailPage />} />
                    <Route path="/settings" element={<SettingsPage />} />
                    <Route path="/prompts" element={<PromptPage />} />
                  </Route>
                </Routes>
              </Suspense>
            </NotificationProvider>
          </AuthProvider>
        </BrowserRouter>
      </ThemeModeProvider>
    </QueryClientProvider>
  );
}

export default App;
