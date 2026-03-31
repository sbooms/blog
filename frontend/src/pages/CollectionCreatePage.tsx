import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import {
  Box,
  Button,
  Card,
  CardActionArea,
  CardContent,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  TextField,
  Typography,
} from "@mui/material";
import {
  Link as LinkIcon,
  TrendingUp as TrendingUpIcon,
  Share as ShareIcon,
  Edit as EditIcon,
  ArrowBack as ArrowBackIcon,
} from "@mui/icons-material";
import { collectionApi } from "../api/collection";
import { useNotification } from "../hooks/useNotification";
import LoadingOverlay from "../components/LoadingOverlay";

type CollectMethod = "url" | "trends" | "sns" | "scenario";

const METHODS = [
  { key: "url" as const, label: "URL 수집", icon: <LinkIcon fontSize="large" />, desc: "URL에서 콘텐츠 추출" },
  { key: "trends" as const, label: "트렌드 수집", icon: <TrendingUpIcon fontSize="large" />, desc: "포털 트렌드 키워드 수집" },
  { key: "sns" as const, label: "SNS 수집", icon: <ShareIcon fontSize="large" />, desc: "SNS 이슈 자동 수집" },
  { key: "scenario" as const, label: "시나리오 생성", icon: <EditIcon fontSize="large" />, desc: "키워드로 시나리오 생성" },
];

export default function CollectionCreatePage() {
  const navigate = useNavigate();
  const { notify } = useNotification();
  const [method, setMethod] = useState<CollectMethod>("url");

  // URL form
  const [url, setUrl] = useState("");
  const urlMutation = useMutation({
    mutationFn: () => collectionApi.collectURL({ url }),
    onSuccess: (res) => {
      notify("success", "URL 수집 완료");
      navigate(`/collection/${res.data.id}`);
    },
    onError: (err: Error) => notify("error", err.message),
  });

  // Trends form
  const [trendSource, setTrendSource] = useState<"google" | "naver">("google");
  const trendMutation = useMutation({
    mutationFn: () => collectionApi.collectTrends({ source: trendSource }),
    onSuccess: (res) => {
      notify("success", `트렌드 ${res.data.collected_count}건 수집, ${res.data.skipped_count}건 스킵`);
      navigate("/collection");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  // SNS form
  const snsMutation = useMutation({
    mutationFn: () => collectionApi.collectSNS(),
    onSuccess: (res) => {
      const msg = `SNS ${res.data.collected_count}건 수집` +
        (res.data.errors.length > 0 ? ` (오류 ${res.data.errors.length}건)` : "");
      notify("success", msg);
      navigate("/collection");
    },
    onError: (err: Error) => notify("error", err.message),
  });

  // Scenario form
  const [keyword, setKeyword] = useState("");
  const [context, setContext] = useState("");
  const scenarioMutation = useMutation({
    mutationFn: () => collectionApi.generateScenario({ keyword, ...(context && { context }) }),
    onSuccess: (res) => {
      notify("success", "시나리오 생성 완료");
      navigate(`/collection/${res.data.id}`);
    },
    onError: (err: Error) => notify("error", err.message),
  });

  const isLoading = urlMutation.isPending || trendMutation.isPending || snsMutation.isPending || scenarioMutation.isPending;

  return (
    <Box>
      <LoadingOverlay open={isLoading} />
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 3 }}>
        <Typography variant="h5">새 수집</Typography>
        <Button startIcon={<ArrowBackIcon />} onClick={() => navigate("/collection")}>
          목록으로
        </Button>
      </Box>

      <Box sx={{ display: "flex", gap: 2, mb: 3 }}>
        {METHODS.map((m) => (
          <Card
            key={m.key}
            variant={method === m.key ? "elevation" : "outlined"}
            sx={{
              flex: 1,
              border: method === m.key ? 2 : 1,
              borderColor: method === m.key ? "primary.main" : "divider",
            }}
          >
            <CardActionArea onClick={() => setMethod(m.key)} sx={{ p: 2, textAlign: "center" }}>
              <CardContent>
                {m.icon}
                <Typography variant="subtitle1" sx={{ mt: 1 }}>{m.label}</Typography>
                <Typography variant="body2" color="text.secondary">{m.desc}</Typography>
              </CardContent>
            </CardActionArea>
          </Card>
        ))}
      </Box>

      <Card sx={{ p: 3 }}>
        {method === "url" && (
          <Box component="form" onSubmit={(e) => { e.preventDefault(); urlMutation.mutate(); }}>
            <TextField
              label="URL"
              fullWidth
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/article"
              required
              type="url"
              sx={{ mb: 2 }}
            />
            <Button type="submit" variant="contained" disabled={!url || isLoading}>
              수집
            </Button>
          </Box>
        )}

        {method === "trends" && (
          <Box component="form" onSubmit={(e) => { e.preventDefault(); trendMutation.mutate(); }}>
            <FormControl sx={{ minWidth: 200, mb: 2 }}>
              <InputLabel>소스</InputLabel>
              <Select value={trendSource} label="소스" onChange={(e) => setTrendSource(e.target.value as "google" | "naver")}>
                <MenuItem value="google">Google Trends</MenuItem>
                <MenuItem value="naver">Naver DataLab</MenuItem>
              </Select>
            </FormControl>
            <Box>
              <Button type="submit" variant="contained" disabled={isLoading}>
                수집
              </Button>
            </Box>
          </Box>
        )}

        {method === "sns" && (
          <Box>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              설정된 SNS 소스에서 자동으로 수집합니다.
            </Typography>
            <Button variant="contained" onClick={() => snsMutation.mutate()} disabled={isLoading}>
              수집 시작
            </Button>
          </Box>
        )}

        {method === "scenario" && (
          <Box component="form" onSubmit={(e) => { e.preventDefault(); scenarioMutation.mutate(); }}>
            <TextField
              label="키워드"
              fullWidth
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              required
              sx={{ mb: 2 }}
            />
            <TextField
              label="컨텍스트 (선택)"
              fullWidth
              multiline
              rows={3}
              value={context}
              onChange={(e) => setContext(e.target.value)}
              sx={{ mb: 2 }}
            />
            <Button type="submit" variant="contained" disabled={!keyword || isLoading}>
              생성
            </Button>
          </Box>
        )}
      </Card>
    </Box>
  );
}
