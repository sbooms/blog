import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Button,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Typography,
} from "@mui/material";
import { Add as AddIcon } from "@mui/icons-material";
import { collectionApi } from "../api/collection";
import DataTable from "../components/DataTable";
import PaginationBar from "../components/PaginationBar";
import StatusChip from "../components/StatusChip";
import { usePagination } from "../hooks/usePagination";
import type { CollectedData, Column } from "../types";
import { SOURCE_TYPE_LABELS } from "../types";

const STATUS_OPTIONS = [
  { value: "", label: "전체" },
  { value: "pending", label: "대기중" },
  { value: "confirmed", label: "확인됨" },
  { value: "processing", label: "처리중" },
  { value: "processed", label: "처리완료" },
  { value: "completed", label: "완료" },
  { value: "failed", label: "실패" },
];

const SOURCE_OPTIONS = [
  { value: "", label: "전체" },
  { value: "manual_url", label: "URL 수동" },
  { value: "auto_trend", label: "트렌드 자동" },
  { value: "auto_sns", label: "SNS 자동" },
  { value: "scenario", label: "시나리오" },
];

const columns: Column<CollectedData>[] = [
  { key: "id", label: "#", width: 60 },
  {
    key: "source_type",
    label: "유형",
    width: 120,
    render: (row) => SOURCE_TYPE_LABELS[row.source_type] || row.source_type,
  },
  {
    key: "summary",
    label: "요약",
    render: (row) => (row.summary ? row.summary.slice(0, 80) + (row.summary.length > 80 ? "..." : "") : "-"),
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

export default function CollectionPage() {
  const navigate = useNavigate();
  const { page, pageSize, setPage, setPageSize } = usePagination();
  const [status, setStatus] = useState("");
  const [sourceType, setSourceType] = useState("");

  const { data } = useQuery({
    queryKey: ["collection", { status, source_type: sourceType, page, page_size: pageSize }],
    queryFn: () =>
      collectionApi.list({
        ...(status && { status }),
        ...(sourceType && { source_type: sourceType }),
        page,
        page_size: pageSize,
      }),
  });

  const result = data?.data;

  return (
    <Box>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">수집 데이터</Typography>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => navigate("/collection/new")}>
          새 수집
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
          <InputLabel>유형</InputLabel>
          <Select value={sourceType} label="유형" onChange={(e) => { setSourceType(e.target.value); setPage(1); }}>
            {SOURCE_OPTIONS.map((o) => (
              <MenuItem key={o.value} value={o.value}>{o.label}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </Box>

      <DataTable
        columns={columns}
        rows={result?.items ?? []}
        onRowClick={(row) => navigate(`/collection/${row.id}`)}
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
    </Box>
  );
}
