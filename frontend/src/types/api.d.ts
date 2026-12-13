/* Generated from FastAPI OpenAPI schema at frontend/src/types/openapi.json.
 * Run `python tasks.py types` to regenerate with openapi-typescript.
 */
export interface components {
  schemas: {
    AnalysisResult: {
      contract_version: string;
      request_id: string;
      created_at: string;
      input_type: 'text' | 'url' | 'image' | 'screenshot';
      sanitized_text: string | null;
      verdict: 'likely_authentic' | 'needs_verification' | 'likely_deceptive' | 'abstain';
      abstain_reason: string | null;
      risk_score: number | null;
      ai_likelihood?: number | null;
      attribution: components['schemas']['Attribution'] | null;
      modules: components['schemas']['ModuleResult'][];
      text_marks: components['schemas']['TextMark'][];
      hotspots: components['schemas']['Hotspot'][];
      sources: components['schemas']['Source'][];
      explanation: components['schemas']['Explanation'];
      warnings: string[];
      is_simulated: boolean;
    };
    Attribution: {
      chatgpt: number;
      claude: number;
      gemini: number;
      human: number;
      unknown: number;
      experimental?: true;
    };
    Explanation: {
      summary: string;
      reasons: string[];
      next_steps: string[];
      limitations: string[];
    };
    Hotspot: {
      x: number;
      y: number;
      width: number;
      height: number;
      score: number;
    };
    ModuleResult: {
      module: 'lexical' | 'stylometry' | 'contextual' | 'word_marks' | 'attribution' | 'image_forensics' | 'consistency' | 'retrieval';
      status: 'ok' | 'skipped' | 'error';
      version: string;
      is_stub: boolean;
      latency_ms?: number;
      signals?: Record<string, number>;
      text_marks?: components['schemas']['TextMark'][];
      hotspots?: components['schemas']['Hotspot'][];
      sources?: components['schemas']['Source'][];
      attribution?: components['schemas']['Attribution'] | null;
      warnings?: string[];
      detail?: string | null;
    };
    Source: {
      claim: string;
      title: string;
      url: string;
      snippet: string;
      retrieved_at: string;
      similarity: number;
      domain_rating: 'trusted' | 'untrusted' | 'unlisted';
      simulated: boolean;
    };
    TextMark: {
      start: number;
      end: number;
      score: number;
    };
  };
}

export interface paths {
  '/api/v1/analyze': {
    post: { responses: { 200: { content: { 'application/json': components['schemas']['AnalysisResult'] } } } };
  };
  '/api/v1/health': { get: { responses: { 200: { content: { 'application/json': { status: string; contract_version: string; stubs: string[] } } } } } };
  '/api/v1/history': { get: { responses: { 200: { content: { 'application/json': { records: Record<string, unknown>[] } } } } } };
}
