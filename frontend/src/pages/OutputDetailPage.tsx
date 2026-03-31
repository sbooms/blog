import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Tab,
  Tabs,
  Typography,
} from "@mui/material";
import {
  ArrowBack as ArrowBackIcon,
  ContentCopy as CopyIcon,
} from "@mui/icons-material";
import ReactMarkdown from "react-markdown";
import { outputApi } from "../api/output";
import ConfirmDialog from "../components/ConfirmDialog";
import LoadingOverlay from "../components/LoadingOverlay";
import { useNotification } from "../hooks/useNotification";
import { PLATFORM_LABELS } from "../types";

export default function OutputDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { notify } = useNotification();
  const [tab, setTab] = useState(0);
  const [deleteOpen, setDeleteOpen] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["output", Number(id)],
    queryFn: () => outputApi.get(Number(id)),
    enabled: !!id,
  });

  const item = data?.data;

  const deleteMutation = useMutation({
    mutationFn: () => outputApi.delete(Number(id)),
    onSuccess: () => {
      notify("success", "삭제 완료");
      navigate("/output");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const handleCopy = async () => {
    if (!item) return;
    try {
      await navigator.clipboard.writeText(item.final_content);
      notify("success", "클립보드에 복사되었습니다");
    } catch {
      notify("error", "복사에 실패했습니다");
    }
  };

  if (isLoading || !item) {
    return <LoadingOverlay open={isLoading} />;
  }

  return (
    <Box>
      <LoadingOverlay open={deleteMutation.isPending} />
      <ConfirmDialog
        open={deleteOpen}
        title="삭제 확인"
        message="이 산출물을 삭제하시겠습니까?"
        confirmLabel="삭제"
        onConfirm={() => deleteMutation.mutate()}
        onCancel={() => setDeleteOpen(false)}
      />

      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">산출물 상세 #{item.id}</Typography>
        <Button startIcon={<ArrowBackIcon />} onClick={() => navigate("/output")}>
          목록으로
        </Button>
      </Box>

      <Box sx={{ display: "flex", gap: 2, mb: 3, alignItems: "center" }}>
        <Chip label={PLATFORM_LABELS[item.platform] || item.platform} size="small" />
        <Chip label={item.format} size="small" variant="outlined" />
        <Typography variant="body2" color="text.secondary">
          {new Date(item.created_at).toLocaleString("ko-KR")}
        </Typography>
      </Box>

      <Box sx={{ borderBottom: 1, borderColor: "divider", mb: 2 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab label="미리보기" />
          <Tab label="원문" />
        </Tabs>
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          {tab === 0 ? (
            item.format === "markdown" ? (
              <Box sx={{ "& h1": { fontSize: "1.5rem" }, "& h2": { fontSize: "1.25rem" } }}>
                <ReactMarkdown>{item.final_content}</ReactMarkdown>
              </Box>
            ) : (
              <Typography sx={{ whiteSpace: "pre-wrap", lineHeight: 1.8 }}>
                {item.final_content}
              </Typography>
            )
          ) : (
            <Box
              sx={{
                fontFamily: "monospace",
                fontSize: 13,
                whiteSpace: "pre-wrap",
                wordBreak: "break-word",
                bgcolor: "background.default",
                p: 2,
                borderRadius: 1,
              }}
            >
              {item.final_content}
            </Box>
          )}
        </CardContent>
      </Card>

      <Box sx={{ display: "flex", gap: 2 }}>
        <Button variant="contained" startIcon={<CopyIcon />} onClick={handleCopy}>
          클립보드 복사
        </Button>
        <Button variant="outlined" color="error" onClick={() => setDeleteOpen(true)}>
          삭제
        </Button>
      </Box>
    </Box>
  );
}
