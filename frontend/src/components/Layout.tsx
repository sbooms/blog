import { useState } from "react";
import { Outlet, useNavigate, useLocation } from "react-router-dom";
import {
  AppBar,
  Box,
  Drawer,
  IconButton,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
  Divider,
  Tooltip,
} from "@mui/material";
import {
  Menu as MenuIcon,
  ChevronLeft as ChevronLeftIcon,
  Dashboard as DashboardIcon,
  CloudDownload as CollectionIcon,
  AutoFixHigh as ProcessingIcon,
  Article as OutputIcon,
  Settings as SettingsIcon,
  Description as PromptIcon,
  DarkMode as DarkModeIcon,
  LightMode as LightModeIcon,
  Logout as LogoutIcon,
} from "@mui/icons-material";
import { useAuth } from "../hooks/useAuth";
import { useThemeMode } from "../hooks/useThemeMode";

const DRAWER_WIDTH = 240;
const DRAWER_COLLAPSED = 64;

const NAV_ITEMS = [
  { path: "/", label: "대시보드", icon: <DashboardIcon /> },
  { path: "/collection", label: "수집", icon: <CollectionIcon /> },
  { path: "/processing", label: "가공", icon: <ProcessingIcon /> },
  { path: "/output", label: "출력", icon: <OutputIcon /> },
  { path: "/settings", label: "설정", icon: <SettingsIcon /> },
  { path: "/prompts", label: "프롬프트", icon: <PromptIcon /> },
];

export default function Layout() {
  const [drawerOpen, setDrawerOpen] = useState(true);
  const { user, logout } = useAuth();
  const { mode, toggleTheme } = useThemeMode();
  const navigate = useNavigate();
  const location = useLocation();

  const drawerWidth = drawerOpen ? DRAWER_WIDTH : DRAWER_COLLAPSED;

  return (
    <Box sx={{ display: "flex", minHeight: "100vh" }}>
      <AppBar
        position="fixed"
        sx={{ zIndex: (theme) => theme.zIndex.drawer + 1 }}
      >
        <Toolbar>
          <IconButton
            color="inherit"
            edge="start"
            onClick={() => setDrawerOpen(!drawerOpen)}
            sx={{ mr: 2 }}
          >
            {drawerOpen ? <ChevronLeftIcon /> : <MenuIcon />}
          </IconButton>
          <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>
            Blog Automation
          </Typography>
          <Tooltip title={mode === "light" ? "다크 모드" : "라이트 모드"}>
            <IconButton color="inherit" onClick={toggleTheme}>
              {mode === "light" ? <DarkModeIcon /> : <LightModeIcon />}
            </IconButton>
          </Tooltip>
          {user && (
            <Typography variant="body2" sx={{ mx: 1 }}>
              {user.username}
            </Typography>
          )}
          <Tooltip title="로그아웃">
            <IconButton color="inherit" onClick={logout}>
              <LogoutIcon />
            </IconButton>
          </Tooltip>
        </Toolbar>
      </AppBar>

      <Drawer
        variant="permanent"
        sx={{
          width: drawerWidth,
          flexShrink: 0,
          transition: "width 0.2s",
          "& .MuiDrawer-paper": {
            width: drawerWidth,
            transition: "width 0.2s",
            overflowX: "hidden",
            boxSizing: "border-box",
          },
        }}
      >
        <Toolbar />
        <Divider />
        <List>
          {NAV_ITEMS.map((item) => (
            <ListItemButton
              key={item.path}
              selected={
                item.path === "/"
                  ? location.pathname === "/"
                  : location.pathname.startsWith(item.path)
              }
              onClick={() => navigate(item.path)}
              sx={{ px: drawerOpen ? 2 : 2.5 }}
            >
              <ListItemIcon sx={{ minWidth: drawerOpen ? 40 : "auto" }}>
                {item.icon}
              </ListItemIcon>
              {drawerOpen && <ListItemText primary={item.label} />}
            </ListItemButton>
          ))}
        </List>
      </Drawer>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: 3,
          mt: 8,
          width: `calc(100% - ${drawerWidth}px)`,
          transition: "width 0.2s",
        }}
      >
        <Outlet />
      </Box>
    </Box>
  );
}
