import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Card,
  CardContent,
  Chip,
  Grid,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Typography,
} from "@mui/material";
import {
  CloudDownload as CollectionIcon,
  AutoFixHigh as ProcessingIcon,
  Article as OutputIcon,
  Circle as CircleIcon,
  PlayArrow as PlayIcon,
} from "@mui/icons-material";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { adminApi } from "../api/admin";
import StatusChip from "../components/StatusChip";
import LoadingOverlay from "../components/LoadingOverlay";
import { useNotification } from "../hooks/useNotification";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@mui/material";
import { STATUS_LABELS, TASK_TYPE_LABELS } from "../types";
import type { DashboardStats, StageCounts } from "../types";

const ACTIVITY_ICONS: Record<string, React.ReactElement> = {
  collection: <CollectionIcon fontSize="small" color="primary" />,
  processing: <ProcessingIcon fontSize="small" color="warning" />,
  output: <OutputIcon fontSize="small" color="success" />,
};

function relativeTime(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "방금 전";
  if (mins < 60) return `${mins}분 전`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}시간 전`;
  const days = Math.floor(hours / 24);
  return `${days}일 전`;
}

function SummaryCards({ stats }: { stats: DashboardStats }) {
  const cards = [
    { label: "오늘 수집", count: stats.today_counts.collected, icon: <CollectionIcon />, color: "#1976d2" },
    { label: "오늘 가공", count: stats.today_counts.processed, icon: <ProcessingIcon />, color: "#ed6c02" },
    { label: "오늘 산출", count: stats.today_counts.output, icon: <OutputIcon />, color: "#2e7d32" },
  ];

  return (
    <Grid container spacing={2} sx={{ mb: 3 }}>
      {cards.map((c) => (
        <Grid item xs={4} key={c.label}>
          <Card>
            <CardContent sx={{ display: "flex", alignItems: "center", gap: 2 }}>
              <Box sx={{ color: c.color, fontSize: 40 }}>{c.icon}</Box>
              <Box>
                <Typography variant="h4">{c.count}</Typography>
                <Typography variant="body2" color="text.secondary">{c.label}</Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
}

function StageStatusPanel({ stageCounts }: { stageCounts: StageCounts }) {
  const stages = [
    { label: "수집", data: stageCounts.collection },
    { label: "가공", data: stageCounts.processing },
    { label: "산출", data: stageCounts.output },
  ];

  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>단계별 현황</Typography>
        {stages.map((stage) => (
          <Box key={stage.label} sx={{ mb: 1.5 }}>
            <Typography variant="subtitle2" sx={{ mb: 0.5 }}>{stage.label}</Typography>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
              {Object.entries(stage.data).map(([status, count]) => (
                <Chip
                  key={status}
                  label={`${STATUS_LABELS[status] || status} ${count}`}
                  size="small"
                  variant="outlined"
                />
              ))}
              {Object.keys(stage.data).length === 0 && (
                <Typography variant="body2" color="text.secondary">-</Typography>
              )}
            </Box>
          </Box>
        ))}
      </CardContent>
    </Card>
  );
}

function WeeklyTrendChart({ data }: { data: DashboardStats["weekly_trend"] }) {
  return (
    <Card sx={{ height: "100%" }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>7일 트렌드</Typography>
        <ResponsiveContainer width="100%" height={250}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" tickFormatter={(v) => v.slice(5)} />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="collected" name="수집" stroke="#1976d2" />
            <Line type="monotone" dataKey="processed" name="가공" stroke="#ed6c02" />
            <Line type="monotone" dataKey="output" name="산출" stroke="#2e7d32" />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const queryClient = useQueryClient();
  const { notify } = useNotification();

  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => adminApi.getDashboard(),
    refetchInterval: 60000,
  });

  const triggerMutation = useMutation({
    mutationFn: (id: number) => adminApi.triggerSchedule(id),
    onSuccess: () => {
      notify("success", "스케줄 실행 완료");
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const stats = data?.data;

  if (isLoading || !stats) {
    return <LoadingOverlay open={isLoading} />;
  }

  return (
    <Box>
      <Typography variant="h5" sx={{ mb: 2 }}>대시보드</Typography>
      <SummaryCards stats={stats} />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={5}>
          <StageStatusPanel stageCounts={stats.stage_counts} />
        </Grid>
        <Grid item xs={7}>
          <WeeklyTrendChart data={stats.weekly_trend} />
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>최근 활동</Typography>
              <List dense>
                {stats.recent_activity.length === 0 ? (
                  <ListItem>
                    <ListItemText primary="활동 없음" />
                  </ListItem>
                ) : (
                  stats.recent_activity.map((a, i) => (
                    <ListItem key={i}>
                      <ListItemIcon sx={{ minWidth: 36 }}>
                        {ACTIVITY_ICONS[a.type] || <CircleIcon fontSize="small" />}
                      </ListItemIcon>
                      <ListItemText
                        primary={a.description}
                        secondary={relativeTime(a.created_at)}
                      />
                      <StatusChip status={a.status} />
                    </ListItem>
                  ))
                )}
              </List>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>스케줄 상태</Typography>
              <List dense>
                {stats.schedules.map((s) => (
                  <ListItem
                    key={s.id}
                    secondaryAction={
                      <Button
                        size="small"
                        startIcon={<PlayIcon />}
                        onClick={() => triggerMutation.mutate(s.id)}
                        disabled={triggerMutation.isPending}
                      >
                        즉시 실행
                      </Button>
                    }
                  >
                    <ListItemIcon sx={{ minWidth: 36 }}>
                      <CircleIcon
                        sx={{ fontSize: 12, color: s.enabled ? "success.main" : "text.disabled" }}
                      />
                    </ListItemIcon>
                    <ListItemText
                      primary={TASK_TYPE_LABELS[s.task_type] || s.task_type}
                      secondary={`${s.cron_expression} | ${s.last_run ? relativeTime(s.last_run) : "실행 이력 없음"}`}
                    />
                  </ListItem>
                ))}
              </List>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
