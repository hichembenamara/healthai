import { apiRequest } from "@/src/lib/api";
import type { AiMealAnalysisResult, MealAnalysisConfig, MealAnalysisResult } from "@/src/types/domain";

export function analyzeMealPhoto(imageBase64: string, mimeType?: string | null) {
  return apiRequest<MealAnalysisResult>("/api/me/analyse-plat", {
    method: "POST",
    body: {
      image_base64: imageBase64,
      mime_type: mimeType || null
    }
  });
}

// Variante via le microservice IA (ai-service). Le backend proxifie
// la requete (auth JWT conservee) vers POST /api/v1/analyze avec X-User-Id, ce
// qui active l'enrichissement MariaDB cote ai-service. Repli automatique cote
// appelant possible vers analyzeMealPhoto en cas d'indisponibilite (502).
export function analyzeMealPhotoViaMicroservice(imageBase64: string, mimeType?: string | null) {
  return apiRequest<AiMealAnalysisResult>("/api/me/analyse-plat-ia", {
    method: "POST",
    body: {
      image_base64: imageBase64,
      mime_type: mimeType || null
    }
  });
}

export function getMealAnalysisConfig() {
  return apiRequest<MealAnalysisConfig>("/api/me/analyse-plat/config");
}
