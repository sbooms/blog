import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Box,
  Chip,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  Typography,
} from "@mui/material";
import { outputApi } from "../api/output";
import DataTable from "../components/DataTable";
import PaginationBar from "../components/PaginationBar";
import { usePagination } from "../hooks/usePagination";
import type { Column, FinalOutput } from "../types";
import { PLATFORM_LABELS } from "../types";

const PLATFORM_OPTIONS = [
  { value: "", label: "전체" },
  { value: "naver", label: "네이버 블로그" },
  { value: "tistory", label: "티스토리" },
];

const columns: Column<FinalOutput>[] = [
  { key: "id", label: "#", width: 60 },
  {
    key: "content_preview",
    label: "미리보기",
    render: (row) => row.content_preview.slice(0, 100) + (row.content_preview.length > 100 ? "..." : ""),
  },
  {
    key: "platform",
    label: "플랫폼",
    width: 120,
    render: (row) => <Chip label={PLATFORM_LABELS[row.platform] || row.platform} size="small" variant="outlined" />,
  },
  {
    key: "format",
    label: "포맷",
    width: 80,
  },
  {
    key: "created_at",
    label: "날짜",
    width: 100,
    render: (row) => new Date(row.created_at).toLocaleDateString("ko-KR"),
  },
];

export default function OutputPage() {
  const navigate = useNavigate();
  const { page, pageSize, setPage, setPageSize } = usePagination();
  const [platform, setPlatform] = useState("");

  const { data } = useQuery({
    queryKey: ["output", { platform, page, page_size: pageSize }],
    queryFn: () =>
      outputApi.list({
        ...(platform && { platform }),
        page,
        page_size: pageSize,
      }),
  });

  const result = data?.data;

  return (
    <Box>
      <Typography variant="h5" sx={{ mb: 2 }}>산출물</Typography>

      <Box sx={{ display: "flex", gap: 2, mb: 2 }}>
        <FormControl size="small" sx={{ minWidth: 140 }}>
          <InputLabel>플랫폼</InputLabel>
          <Select value={platform} label="플랫폼" onChange={(e) => { setPlatform(e.target.value); setPage(1); }}>
            {PLATFORM_OPTIONS.map((o) => (
              <MenuItem key={o.value} value={o.value}>{o.label}</MenuItem>
            ))}
          </Select>
        </FormControl>
      </Box>

      <DataTable
        columns={columns}
        rows={result?.items ?? []}
        onRowClick={(row) => navigate(`/output/${row.id}`)}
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
