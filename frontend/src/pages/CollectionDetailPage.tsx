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
  Typography,
} from "@mui/material";
import { ArrowBack as ArrowBackIcon } from "@mui/icons-material";
import { collectionApi } from "../api/collection";
import ConfirmDialog from "../components/ConfirmDialog";
import LoadingOverlay from "../components/LoadingOverlay";
import StatusChip from "../components/StatusChip";
import { useNotification } from "../hooks/useNotification";
import { SOURCE_TYPE_LABELS } from "../types";

export default function CollectionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { notify } = useNotification();
  const [deleteOpen, setDeleteOpen] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["collection", Number(id)],
    queryFn: () => collectionApi.get(Number(id)),
    enabled: !!id,
  });

  const item = data?.data;

  const summarizeMutation = useMutation({
    mutationFn: () => collectionApi.summarize(Number(id)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["collection", Number(id)] });
      notify("success", "요약 생성 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const confirmMutation = useMutation({
    mutationFn: () => collectionApi.confirm(Number(id)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["collection", Number(id)] });
      notify("success", "시나리오 컨펌 완료");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: () => collectionApi.delete(Number(id)),
    onSuccess: () => {
      notify("success", "삭제 완료");
      navigate("/collection");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  if (isLoading || !item) {
    return <LoadingOverlay open={isLoading} />;
  }

  return (
    <Box>
      <LoadingOverlay open={summarizeMutation.isPending || confirmMutation.isPending || deleteMutation.isPending} />
      <ConfirmDialog
        open={deleteOpen}
        title="삭제 확인"
        message="이 수집 데이터를 삭제하시겠습니까?"
        confirmLabel="삭제"
        onConfirm={() => deleteMutation.mutate()}
        onCancel={() => setDeleteOpen(false)}
      />

      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">수집 상세 #{item.id}</Typography>
        <Button startIcon={<ArrowBackIcon />} onClick={() => navigate("/collection")}>
          목록으로
        </Button>
      </Box>

      <Box sx={{ display: "flex", gap: 2, mb: 3, alignItems: "center" }}>
        <Chip label={SOURCE_TYPE_LABELS[item.source_type] || item.source_type} size="small" />
        <StatusChip status={item.status} />
        <Typography variant="body2" color="text.secondary">
          {new Date(item.created_at).toLocaleString("ko-KR")}
        </Typography>
        {item.source_url && (
          <Typography variant="body2" color="text.secondary" sx={{ ml: 1 }}>
            URL: {item.source_url}
          </Typography>
        )}
      </Box>

      <Card sx={{ mb: 2 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>요약</Typography>
          <Divider sx={{ mb: 1 }} />
          {item.summary ? (
            <Typography variant="body1" sx={{ whiteSpace: "pre-wrap" }}>{item.summary}</Typography>
          ) : (
            <Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                요약 없음
              </Typography>
              <Button
                variant="outlined"
                size="small"
                onClick={() => summarizeMutation.mutate()}
                disabled={summarizeMutation.isPending}
              >
                요약 생성
              </Button>
            </Box>
          )}
        </CardContent>
      </Card>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>원본 콘텐츠</Typography>
          <Divider sx={{ mb: 1 }} />
          <Box
            sx={{
              maxHeight: 400,
              overflow: "auto",
              bgcolor: "background.default",
              p: 2,
              borderRadius: 1,
              fontFamily: "monospace",
              fontSize: 13,
              whiteSpace: "pre-wrap",
              wordBreak: "break-word",
            }}
          >
            {item.raw_content || "-"}
          </Box>
        </CardContent>
      </Card>

      <Box sx={{ display: "flex", gap: 2 }}>
        {item.source_type === "scenario" && item.status === "pending" && (
          <Button
            variant="contained"
            onClick={() => confirmMutation.mutate()}
            disabled={confirmMutation.isPending}
          >
            컨펌
          </Button>
        )}
        <Button variant="outlined" color="error" onClick={() => setDeleteOpen(true)}>
          삭제
        </Button>
      </Box>
    </Box>
  );
}
