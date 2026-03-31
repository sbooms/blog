import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  IconButton,
  List,
  ListItem,
  ListItemText,
  Switch,
  TextField,
  Typography,
} from "@mui/material";
import {
  Check as CheckIcon,
  Close as CloseIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  PlayArrow as PlayIcon,
  Add as AddIcon,
} from "@mui/icons-material";
import { adminApi } from "../api/admin";
import { useNotification } from "../hooks/useNotification";
import type { SNSSourceConfig } from "../types";
import { TASK_TYPE_LABELS } from "../types";

// LLM Settings Section
function LLMSettingsSection() {
  const queryClient = useQueryClient();
  const { notify } = useNotification();
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [editValue, setEditValue] = useState("");

  const { data } = useQuery({
    queryKey: ["settings"],
    queryFn: () => adminApi.getSettings(),
  });

  const saveMutation = useMutation({
    mutationFn: ({ key, value }: { key: string; value: string }) =>
      adminApi.updateSetting(key, value),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setEditingKey(null);
      notify("success", "설정 저장 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const llmSettings = (data?.data ?? []).filter(
    (s) => s.key === "gemini_api_key" || s.key === "default_llm_model"
  );

  const LABELS: Record<string, string> = {
    gemini_api_key: "Gemini API Key",
    default_llm_model: "기본 모델",
  };

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>LLM 설정</Typography>
        <List>
          {llmSettings.map((s) => (
            <ListItem key={s.key} divider>
              <ListItemText
                primary={LABELS[s.key] || s.key}
                secondary={
                  editingKey === s.key ? (
                    <TextField
                      size="small"
                      value={editValue}
                      onChange={(e) => setEditValue(e.target.value)}
                      sx={{ mt: 0.5, width: 300 }}
                      autoFocus
                    />
                  ) : (
                    s.value
                  )
                }
              />
              {editingKey === s.key ? (
                <Box>
                  <IconButton
                    size="small"
                    onClick={() => saveMutation.mutate({ key: s.key, value: editValue })}
                  >
                    <CheckIcon />
                  </IconButton>
                  <IconButton size="small" onClick={() => setEditingKey(null)}>
                    <CloseIcon />
                  </IconButton>
                </Box>
              ) : (
                <IconButton
                  size="small"
                  onClick={() => {
                    setEditingKey(s.key);
                    setEditValue(s.value);
                  }}
                >
                  <EditIcon />
                </IconButton>
              )}
            </ListItem>
          ))}
        </List>
      </CardContent>
    </Card>
  );
}

// SNS Sources Section
function SNSSourcesSection() {
  const queryClient = useQueryClient();
  const { notify } = useNotification();
  const [addOpen, setAddOpen] = useState(false);
  const [newUrl, setNewUrl] = useState("");

  const { data } = useQuery({
    queryKey: ["settings"],
    queryFn: () => adminApi.getSettings(),
  });

  const snsSettingRaw = (data?.data ?? []).find((s) => s.key === "sns_sources")?.value ?? "[]";
  let sources: SNSSourceConfig[] = [];
  try {
    sources = JSON.parse(snsSettingRaw);
  } catch {
    sources = [];
  }

  const saveMutation = useMutation({
    mutationFn: (updated: SNSSourceConfig[]) =>
      adminApi.updateSetting("sns_sources", JSON.stringify(updated)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      notify("success", "SNS 소스 저장 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const toggleSource = (index: number) => {
    const updated = sources.map((s, i) => (i === index ? { ...s, enabled: !s.enabled } : s));
    saveMutation.mutate(updated);
  };

  const removeSource = (index: number) => {
    const updated = sources.filter((_, i) => i !== index);
    saveMutation.mutate(updated);
  };

  const addSource = () => {
    if (!newUrl) return;
    const updated = [...sources, { platform: "twitter", account_url: newUrl, enabled: true }];
    saveMutation.mutate(updated);
    setNewUrl("");
    setAddOpen(false);
  };

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 1 }}>
          <Typography variant="h6">SNS 소스 설정</Typography>
          <Button size="small" startIcon={<AddIcon />} onClick={() => setAddOpen(true)}>
            소스 추가
          </Button>
        </Box>
        <List>
          {sources.map((s, i) => (
            <ListItem key={i} divider>
              <Switch checked={s.enabled} onChange={() => toggleSource(i)} size="small" />
              <Chip label={s.platform} size="small" sx={{ mx: 1 }} />
              <ListItemText primary={s.account_url} />
              <IconButton size="small" color="error" onClick={() => removeSource(i)}>
                <DeleteIcon />
              </IconButton>
            </ListItem>
          ))}
          {sources.length === 0 && (
            <Typography variant="body2" color="text.secondary" sx={{ py: 1 }}>
              설정된 SNS 소스가 없습니다
            </Typography>
          )}
        </List>
      </CardContent>

      <Dialog open={addOpen} onClose={() => setAddOpen(false)} maxWidth="xs" fullWidth>
        <DialogTitle>SNS 소스 추가</DialogTitle>
        <DialogContent>
          <TextField
            label="Account URL"
            fullWidth
            value={newUrl}
            onChange={(e) => setNewUrl(e.target.value)}
            placeholder="https://x.com/username"
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAddOpen(false)}>취소</Button>
          <Button variant="contained" onClick={addSource} disabled={!newUrl}>
            추가
          </Button>
        </DialogActions>
      </Dialog>
    </Card>
  );
}

// Schedule Config Section
function ScheduleConfigSection() {
  const queryClient = useQueryClient();
  const { notify } = useNotification();
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editCron, setEditCron] = useState("");

  const { data } = useQuery({
    queryKey: ["schedules"],
    queryFn: () => adminApi.getSchedules(),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, ...body }: { id: number; cron_expression?: string; enabled?: boolean }) =>
      adminApi.updateSchedule(id, body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schedules"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setEditingId(null);
      notify("success", "스케줄 저장 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const triggerMutation = useMutation({
    mutationFn: (id: number) => adminApi.triggerSchedule(id),
    onSuccess: () => {
      notify("success", "스케줄 실행 완료");
      queryClient.invalidateQueries({ queryKey: ["schedules"] });
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const schedules = data?.data ?? [];

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>스케줄 설정</Typography>
        <List>
          {schedules.map((s) => (
            <ListItem key={s.id} divider>
              <ListItemText
                primary={TASK_TYPE_LABELS[s.task_type] || s.task_type}
                secondary={
                  editingId === s.id ? (
                    <Box sx={{ display: "flex", gap: 1, mt: 0.5 }}>
                      <TextField
                        size="small"
                        value={editCron}
                        onChange={(e) => setEditCron(e.target.value)}
                        sx={{ width: 200 }}
                      />
                      <IconButton
                        size="small"
                        onClick={() => updateMutation.mutate({ id: s.id, cron_expression: editCron })}
                      >
                        <CheckIcon />
                      </IconButton>
                      <IconButton size="small" onClick={() => setEditingId(null)}>
                        <CloseIcon />
                      </IconButton>
                    </Box>
                  ) : (
                    <Box
                      component="span"
                      onClick={() => {
                        setEditingId(s.id);
                        setEditCron(s.cron_expression);
                      }}
                      sx={{ cursor: "pointer", "&:hover": { textDecoration: "underline" } }}
                    >
                      {s.cron_expression}
                    </Box>
                  )
                }
              />
              <Switch
                checked={s.enabled}
                onChange={() => updateMutation.mutate({ id: s.id, enabled: !s.enabled })}
                size="small"
                sx={{ mx: 1 }}
              />
              <Button
                size="small"
                startIcon={<PlayIcon />}
                onClick={() => triggerMutation.mutate(s.id)}
                disabled={triggerMutation.isPending}
              >
                즉시 실행
              </Button>
            </ListItem>
          ))}
        </List>
      </CardContent>
    </Card>
  );
}

export default function SettingsPage() {
  const navigate = useNavigate();

  return (
    <Box>
      <Typography variant="h5" sx={{ mb: 2 }}>설정</Typography>
      <LLMSettingsSection />
      <SNSSourcesSection />
      <ScheduleConfigSection />
      <Divider sx={{ my: 2 }} />
      <Button variant="outlined" onClick={() => navigate("/prompts")}>
        프롬프트 관리
      </Button>
    </Box>
  );
}
