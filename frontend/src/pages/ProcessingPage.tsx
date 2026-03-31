import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  FormControlLabel,
  InputLabel,
  MenuItem,
  Radio,
  RadioGroup,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from "@mui/material";
import { Add as AddIcon } from "@mui/icons-material";
import { collectionApi } from "../api/collection";
import { processingApi } from "../api/processing";
import DataTable from "../components/DataTable";
import LoadingOverlay from "../components/LoadingOverlay";
import PaginationBar from "../components/PaginationBar";
import StatusChip from "../components/StatusChip";
import { useNotification } from "../hooks/useNotification";
import { usePagination } from "../hooks/usePagination";
import type { CollectedData, Column, ProcessedData } from "../types";
import { SOURCE_TYPE_LABELS } from "../types";

const STATUS_OPTIONS = [
  { value: "", label: "전체" },
  { value: "pending", label: "대기중" },
  { value: "processed", label: "처리완료" },
  { value: "failed", label: "실패" },
];

const MODE_OPTIONS = [
  { value: "", label: "전체" },
  { value: "manual", label: "수동" },
  { value: "auto", label: "자동" },
];

const columns: Column<ProcessedData>[] = [
  { key: "id", label: "#", width: 60 },
  {
    key: "draft_content_preview",
    label: "초안 미리보기",
    render: (row) => row.draft_content_preview.slice(0, 100) + (row.draft_content_preview.length > 100 ? "..." : ""),
  },
  {
    key: "processing_mode",
    label: "모드",
    width: 80,
    render: (row) => <Chip label={row.processing_mode === "manual" ? "수동" : "자동"} size="small" variant="outlined" />,
  },
  {
    key: "status",
    label: "상태",
    width: 100,
    render: (row) => <StatusChip status={row.status} />,
  },
  {
    key: "created_at",
    label: "날짜",
    width: 100,
    render: (row) => new Date(row.created_at).toLocaleDateString("ko-KR"),
  },
];

export default function ProcessingPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { page, pageSize, setPage, setPageSize } = usePagination();
  const [status, setStatus] = useState("");
  const [mode, setMode] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);

  const { data } = useQuery({
    queryKey: ["processing", { status, processing_mode: mode, page, page_size: pageSize }],
    queryFn: () =>
      processingApi.list({
        ...(status && { status }),
        ...(mode && { processing_mode: mode }),
        page,
        page_size: pageSize,
      }),
  });

  const result = data?.data;

  return (
    <Box>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">가공 데이터</Typography>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setDialogOpen(true)}>
          수동 가공
        </Button>
      </Box>

      <Box sx={{ display: "flex", gap: 2, mb: 2 }}>
        <FormControl size="small" sx={{ minWidth: 120 }}>
          <InputLabel>상태</InputLabel>
          <Select value={status} label="상태" onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            {STATUS_OPTIONS.map((o) => (
              <MenuItem key={o.value} value={o.value}>{o.label}</MenuItem>
            ))}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 120 }}>
          <InputLabel>모드</InputLabel>
          <Select value={mode} label="모드" onChange={(e) => { setMode(e.target.value); setPage(1); }}>
            {MODE_OPTIONS.map((o) => (
              <MenuItem key={o.value} value={o.value}>{o.label}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </Box>

      <DataTable
        columns={columns}
        rows={result?.items ?? []}
        onRowClick={(row) => navigate(`/processing/${row.id}`)}
      />

      {result && (
        <PaginationBar
          page={result.page}
          totalPages={result.total_pages}
          pageSize={pageSize}
          total={result.total}
          onPageChange={setPage}
          onPageSizeChange={setPageSize}
        />
      )}

      {dialogOpen && (
        <ManualProcessDialog
          open={dialogOpen}
          onClose={() => setDialogOpen(false)}
          onSuccess={() => {
            setDialogOpen(false);
            queryClient.invalidateQueries({ queryKey: ["processing"] });
          }}
        />
      )}
    </Box>
  );
}

function ManualProcessDialog({
  open,
  onClose,
  onSuccess,
}: {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const { notify } = useNotification();
  const [processMode, setProcessMode] = useState<"merge" | "individual">("merge");
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  const { data: collectionData, isLoading: loadingCollection } = useQuery({
    queryKey: ["collection", { status: "pending,confirmed", page_size: 100 }],
    queryFn: () => collectionApi.list({ status: "pending,confirmed", page_size: 100 }),
    enabled: open,
  });

  const items: CollectedData[] = collectionData?.data?.items ?? [];

  const processMutation = useMutation({
    mutationFn: () => processingApi.processManual({ collected_ids: selectedIds, mode: processMode }),
    onSuccess: (res) => {
      const d = res.data;
      notify("success", `가공 완료: ${d.processed_count}건 성공` + (d.failed_count > 0 ? `, ${d.failed_count}건 실패` : ""));
      onSuccess();
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const toggleItem = (id: number) => {
    setSelectedIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <LoadingOverlay open={processMutation.isPending} />
      <DialogTitle>수동 가공</DialogTitle>
      <DialogContent>
        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle2" sx={{ mb: 1 }}>가공 모드</Typography>
          <RadioGroup row value={processMode} onChange={(e) => setProcessMode(e.target.value as "merge" | "individual")}>
            <FormControlLabel value="merge" control={<Radio />} label="합치기" />
            <FormControlLabel value="individual" control={<Radio />} label="개별" />
          </RadioGroup>
        </Box>

        <Typography variant="subtitle2" sx={{ mb: 1 }}>수집 데이터 선택</Typography>
        <TableContainer sx={{ maxHeight: 400 }}>
          <Table size="small" stickyHeader>
            <TableHead>
              <TableRow>
                <TableCell padding="checkbox" />
                <TableCell>#</TableCell>
                <TableCell>유형</TableCell>
                <TableCell>요약</TableCell>
                <TableCell>상태</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loadingCollection ? (
                <TableRow>
                  <TableCell colSpan={5} align="center">로딩 중...</TableCell>
                </TableRow>
              ) : items.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} align="center">수집 데이터가 없습니다</TableCell>
                </TableRow>
              ) : (
                items.map((item) => {
                  const disabled = item.source_type === "scenario" && item.status === "pending";
                  return (
                    <Tooltip key={item.id} title={disabled ? "컨펌 필요" : ""} placement="left">
                      <TableRow
                        hover={!disabled}
                        onClick={() => !disabled && toggleItem(item.id)}
                        sx={{ opacity: disabled ? 0.5 : 1, cursor: disabled ? "not-allowed" : "pointer" }}
                      >
                        <TableCell padding="checkbox">
                          <Checkbox checked={selectedIds.includes(item.id)} disabled={disabled} />
                        </TableCell>
                        <TableCell>{item.id}</TableCell>
                        <TableCell>{SOURCE_TYPE_LABELS[item.source_type] || item.source_type}</TableCell>
                        <TableCell>{item.summary?.slice(0, 60) || "-"}</TableCell>
                        <TableCell><StatusChip status={item.status} /></TableCell>
                      </TableRow>
                    </Tooltip>
                  );
                })
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </DialogContent>
      <DialogActions sx={{ justifyContent: "space-between", px: 3, pb: 2 }}>
        <Typography variant="body2" color="text.secondary">선택: {selectedIds.length}건</Typography>
        <Box sx={{ display: "flex", gap: 1 }}>
          <Button onClick={onClose}>취소</Button>
          <Button
            variant="contained"
            onClick={() => processMutation.mutate()}
            disabled={selectedIds.length === 0 || processMutation.isPending}
          >
            가공 실행
          </Button>
        </Box>
      </DialogActions>
    </Dialog>
  );
}
