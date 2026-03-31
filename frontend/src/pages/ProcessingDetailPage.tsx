import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Divider,
  Menu,
  MenuItem,
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import {
  ArrowBack as ArrowBackIcon,
  ArrowDropDown as ArrowDropDownIcon,
} from "@mui/icons-material";
import { outputApi } from "../api/output";
import { processingApi } from "../api/processing";
import ConfirmDialog from "../components/ConfirmDialog";
import LoadingOverlay from "../components/LoadingOverlay";
import StatusChip from "../components/StatusChip";
import { useNotification } from "../hooks/useNotification";
import { SOURCE_TYPE_LABELS } from "../types";

export default function ProcessingDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { notify } = useNotification();
  const [tab, setTab] = useState(0);
  const [draft, setDraft] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [menuAnchor, setMenuAnchor] = useState<null | HTMLElement>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["processing", Number(id)],
    queryFn: () => processingApi.get(Number(id)),
    enabled: !!id,
  });

  const item = data?.data;
  const currentDraft = draft ?? item?.draft_content ?? "";
  const isDirty = draft !== null && draft !== item?.draft_content;

  const saveMutation = useMutation({
    mutationFn: () => processingApi.updateDraft(Number(id), { draft_content: currentDraft }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["processing", Number(id)] });
      setDraft(null);
      notify("success", "초안 저장 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const generateMutation = useMutation({
    mutationFn: (platform: "naver" | "tistory") =>
      outputApi.generate({ processed_id: Number(id), platform }),
    onSuccess: (res) => {
      notify("success", "산출물 생성 완료");
      navigate(`/output/${res.data.id}`);
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: () => processingApi.delete(Number(id)),
    onSuccess: () => {
      notify("success", "삭제 완료");
      navigate("/processing");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  if (isLoading || !item) {
    return <LoadingOverlay open={isLoading} />;
  }

  return (
    <Box>
      <LoadingOverlay open={saveMutation.isPending || generateMutation.isPending || deleteMutation.isPending} />
      <ConfirmDialog
        open={deleteOpen}
        title="삭제 확인"
        message="이 가공 데이터를 삭제하시겠습니까?"
        confirmLabel="삭제"
        onConfirm={() => deleteMutation.mutate()}
        onCancel={() => setDeleteOpen(false)}
      />

      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">가공 상세 #{item.id}</Typography>
        <Button startIcon={<ArrowBackIcon />} onClick={() => navigate("/processing")}>
          목록으로
        </Button>
      </Box>

      <Box sx={{ display: "flex", gap: 2, mb: 3, alignItems: "center" }}>
        <Chip label={item.processing_mode === "manual" ? "수동" : "자동"} size="small" />
        <StatusChip status={item.status} />
        <Typography variant="body2" color="text.secondary">
          {new Date(item.created_at).toLocaleString("ko-KR")}
        </Typography>
      </Box>

      <Box sx={{ borderBottom: 1, borderColor: "divider", mb: 2 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab label="초안" />
          <Tab label="원본 데이터" />
        </Tabs>
      </Box>

      {tab === 0 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <TextField
              fullWidth
              multiline
              minRows={12}
              maxRows={30}
              value={currentDraft}
              onChange={(e) => setDraft(e.target.value)}
              sx={{ fontFamily: "monospace" }}
            />
            <Box sx={{ mt: 2 }}>
              <Button
                variant="contained"
                onClick={() => saveMutation.mutate()}
                disabled={!isDirty || saveMutation.isPending}
              >
                저장
              </Button>
            </Box>
          </CardContent>
        </Card>
      )}

      {tab === 1 && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            {item.source ? (
              <Box>
                <Typography variant="subtitle2">수집 데이터 #{item.source.id}</Typography>
                <Typography variant="body2" color="text.secondary">
                  유형: {SOURCE_TYPE_LABELS[item.source.source_type] || item.source.source_type}
                </Typography>
                {item.source.summary && (
                  <Typography variant="body2" sx={{ mt: 1 }}>{item.source.summary}</Typography>
                )}
                <Button
                  size="small"
                  sx={{ mt: 1 }}
                  onClick={() => navigate(`/collection/${item.source!.id}`)}
                >
                  상세 보기
                </Button>
              </Box>
            ) : (
              <Typography color="text.secondary">원본 데이터 없음</Typography>
            )}
          </CardContent>
        </Card>
      )}

      <Divider sx={{ my: 2 }} />

      <Box sx={{ display: "flex", gap: 2 }}>
        <Button
          variant="contained"
          endIcon={<ArrowDropDownIcon />}
          onClick={(e) => setMenuAnchor(e.currentTarget)}
        >
          산출물 생성
        </Button>
        <Menu anchorEl={menuAnchor} open={!!menuAnchor} onClose={() => setMenuAnchor(null)}>
          <MenuItem onClick={() => { setMenuAnchor(null); generateMutation.mutate("naver"); }}>
            네이버 블로그
          </MenuItem>
          <MenuItem onClick={() => { setMenuAnchor(null); generateMutation.mutate("tistory"); }}>
            티스토리
          </MenuItem>
        </Menu>
        <Button variant="outlined" color="error" onClick={() => setDeleteOpen(true)}>
          삭제
        </Button>
      </Box>
    </Box>
  );
}
