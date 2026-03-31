import { createTheme } from "@mui/material/styles";
import type { ThemeMode } from "./types";

export const getTheme = (mode: ThemeMode) =>
  createTheme({
    palette: {
      mode,
      ...(mode === "light"
        ? {
            primary: { main: "#1976d2" },
            secondary: { main: "#9c27b0" },
            background: { default: "#f5f5f5", paper: "#ffffff" },
          }
        : {
            primary: { main: "#90caf9" },
            secondary: { main: "#ce93d8" },
            background: { default: "#121212", paper: "#1e1e1e" },
          }),
    },
    typography: {
      fontFamily: '"Pretendard", "Roboto", "Helvetica", "Arial", sans-serif',
      h5: { fontWeight: 600 },
      h6: { fontWeight: 600 },
    },
    components: {
      MuiButton: {
        styleOverrides: {
          root: { textTransform: "none", borderRadius: 8 },
        },
      },
      MuiCard: {
        styleOverrides: {
          root: { borderRadius: 12 },
        },
      },
      MuiPaper: {
        styleOverrides: {
          root: { borderRadius: 8 },
        },
      },
    },
  });
