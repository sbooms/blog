import { Chip } from "@mui/material";
import { STATUS_COLORS, STATUS_LABELS } from "../types";

interface StatusChipProps {
  status: string;
}

export default function StatusChip({ status }: StatusChipProps) {
  return (
    <Chip
      label={STATUS_LABELS[status] || status}
      color={STATUS_COLORS[status] || "default"}
      size="small"
      variant="outlined"
    />
  );
}
