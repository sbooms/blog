import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Typography,
} from "@mui/material";
import { Add as AddIcon } from "@mui/icons-material";
import { adminApi } from "../api/admin";
import DataTable from "../components/DataTable";
import ConfirmDialog from "../components/ConfirmDialog";
import { useNotification } from "../hooks/useNotification";
import type { Column, PromptTemplate } from "../types";
import { SEED_TEMPLATES } from "../types";

const columns: Column<PromptTemplate>[] = [
  { key: "id", label: "#", width: 60 },
  { key: "name", label: "이름", width: 200 },
  {
    key: "category",
    label: "카테고리",
    width: 120,
    render: (row) => <Chip label={row.category} size="small" variant="outlined" />,
  },
  {
    key: "updated_at",
    label: "수정일",
    width: 120,
    render: (row) => new Date(row.updated_at).toLocaleDateString("ko-KR"),
  },
];

const CATEGORIES = ["collection", "processing", "output"];

export default function PromptPage() {
  const queryClient = useQueryClient();
  const [editItem, setEditItem] = useState<PromptTemplate | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const { data } = useQuery({
    queryKey: ["prompts"],
    queryFn: () => adminApi.getPrompts(),
  });

  const prompts = data?.data ?? [];

  return (
    <Box>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Typography variant="h5">프롬프트 관리</Typography>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setCreateOpen(true)}>
          새 템플릿
        </Button>
      </Box>

      <DataTable
        columns={columns}
        rows={prompts}
        onRowClick={(row) => setEditItem(row)}
      />

      {(editItem || createOpen) && (
        <PromptEditDialog
          open
          item={editItem}
          onClose={() => { setEditItem(null); setCreateOpen(false); }}
          onSaved={() => {
            setEditItem(null);
            setCreateOpen(false);
            queryClient.invalidateQueries({ queryKey: ["prompts"] });
          }}
        />
      )}
    </Box>
  );
}

function PromptEditDialog({
  open,
  item,
  onClose,
  onSaved,
}: {
  open: boolean;
  item: PromptTemplate | null;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { notify } = useNotification();
  const isNew = !item;
  const isSeed = item ? SEED_TEMPLATES.includes(item.name) : false;

  const [name, setName] = useState(item?.name ?? "");
  const [category, setCategory] = useState(item?.category ?? "collection");
  const [templateText, setTemplateText] = useState(item?.template_text ?? "");
  const [deleteOpen, setDeleteOpen] = useState(false);

  // Detect variables
  const variables = [...new Set((templateText.match(/\{(\w+)\}/g) || []).map((m) => m.slice(1, -1)))];

  const saveMutation = useMutation({
    mutationFn: () => {
      if (isNew) {
        return adminApi.createPrompt({ name, template_text: templateText, category });
      }
      return adminApi.updatePrompt(item!.id, {
        ...(name !== item!.name && { name }),
        template_text: templateText,
        category,
      });
    },
    onSuccess: () => {
      notify("success", isNew ? "템플릿 생성 완료" : "템플릿 저장 완료");
      onSaved();
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: () => adminApi.deletePrompt(item!.id),
    onSuccess: () => {
      notify("success", "템플릿 삭제 완료");
      onSaved();
    },
    onError: (err: Error) => notify("error", err.message),
  });

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>{isNew ? "새 프롬프트" : "프롬프트 편집"}</DialogTitle>
      <DialogContent>
        <TextField
          label="이름"
          fullWidth
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={isSeed}
          required
          sx={{ mt: 1, mb: 2 }}
        />
        <FormControl fullWidth sx={{ mb: 2 }}>
          <InputLabel>카테고리</InputLabel>
          <Select value={category} label="카테고리" onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => (
              <MenuItem key={c} value={c}>{c}</MenuItem>
            ))}
          </Select>
        </FormControl>
        <TextField
          label="템플릿"
          fullWidth
          multiline
          minRows={10}
          maxRows={25}
          value={templateText}
          onChange={(e) => setTemplateText(e.target.value)}
          sx={{ fontFamily: "monospace", mb: 1 }}
        />
        {variables.length > 0 && (
          <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap" }}>
            <Typography variant="caption" color="text.secondary" sx={{ mr: 1 }}>
              변수:
            </Typography>
            {variables.map((v) => (
              <Chip key={v} label={`{${v}}`} size="small" variant="outlined" />
            ))}
          </Box>
        )}
      </DialogContent>
      <DialogActions sx={{ justifyContent: "space-between", px: 3, pb: 2 }}>
        <Box>
          {!isNew && !isSeed && (
            <Button color="error" onClick={() => setDeleteOpen(true)}>
              삭제
            </Button>
          )}
        </Box>
        <Box sx={{ display: "flex", gap: 1 }}>
          <Button onClick={onClose}>취소</Button>
          <Button
            variant="contained"
            onClick={() => saveMutation.mutate()}
            disabled={!name || !templateText || saveMutation.isPending}
          >
            저장
          </Button>
        </Box>
      </DialogActions>

      <ConfirmDialog
        open={deleteOpen}
        title="삭제 확인"
        message="이 프롬프트 템플릿을 삭제하시겠습니까?"
        confirmLabel="삭제"
        onConfirm={() => deleteMutation.mutate()}
        onCancel={() => setDeleteOpen(false)}
      />
    </Dialog>
  );
}
