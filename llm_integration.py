import os
try:
    import streamlit as _st
except Exception:
    _st = None

class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str = "text-bison-001"):
        # priority: explicit arg -> Streamlit secrets -> ENV -> GOOGLE_APPLICATION_CREDENTIALS (ADC)
        api_key = api_key or (_st.secrets.get("GENERATIVE_API_KEY") if _st and "GENERATIVE_API_KEY" in _st.secrets else None) \
                  or os.getenv("GENERATIVE_API_KEY")
        if not api_key and not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            raise RuntimeError("Set GENERATIVE_API_KEY or GOOGLE_APPLICATION_CREDENTIALS for Google Generative AI")
        self.api_key = api_key
        self.model = model

        # try configure SDK if available
        if genai is not None:
            try:
                genai.configure(api_key=self.api_key)
                self._sdk = genai
            except Exception:
                self._sdk = None
        else:
            self._sdk = None

    def _call_sdk(self, prompt: str, max_output_tokens: int, temperature: float) -> str:
        g = self._sdk
        if g is None:
            raise RuntimeError("SDK not available")

        # try common method names across SDK versions
        # 1) genai.generate(...)
        try:
            if hasattr(g, "generate"):
                resp = g.generate(model=self.model, prompt=prompt, max_output_tokens=max_output_tokens, temperature=temperature)
                return getattr(resp, "text", str(resp))
        except Exception:
            pass

        # 2) genai.generate_text(...)
        try:
            if hasattr(g, "generate_text"):
                resp = g.generate_text(model=self.model, prompt=prompt, max_output_tokens=max_output_tokens, temperature=temperature)
                return getattr(resp, "text", getattr(resp, "output", str(resp)))
        except Exception:
            pass

        # 3) genai.text.generate(...)
        try:
            if hasattr(g, "text") and hasattr(g.text, "generate"):
                resp = g.text.generate(model=self.model, prompt=prompt, max_output_tokens=max_output_tokens, temperature=temperature)
                # common shape: resp.candidates[0].output or resp.candidates[0].content
                try:
                    return resp.candidates[0].output
                except Exception:
                    return str(resp)
        except Exception:
            pass

        raise RuntimeError("No supported SDK call available")

    def _call_rest(self, prompt: str, max_output_tokens: int, temperature: float) -> str:
        import requests  # local import so requests is optional until needed

        # Normalize model id: allow either "text-bison-001" or "models/text-bison-001"
        model_id = self.model
        if model_id.startswith("models/"):
            model_id = model_id.split("/", 1)[1]

        # Use canonical v1 endpoint and send API key as ?key= if it's an API key.
        endpoints = [
            f"https://generativelanguage.googleapis.com/v1/models/{model_id}:generateText",
            f"https://generativelanguage.googleapis.com/v1beta2/models/{model_id}:generateText",
        ]

        # Detect whether the provided key looks like an OAuth access token (starts with 'ya29.')
        headers = {"Content-Type": "application/json"}
        params = {}
        if self.api_key and str(self.api_key).startswith("ya29."):
            headers["Authorization"] = f"Bearer {self.api_key}"
        else:
            params["key"] = self.api_key

        body = {
            "prompt": {"text": prompt},
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        }

        last_err = None
        for url in endpoints:
            try:
                r = requests.post(url, headers=headers, params=params, json=body, timeout=20)
                r.raise_for_status()
                j = r.json()
                # extract text from known shapes
                if isinstance(j, dict):
                    if "candidates" in j and j["candidates"]:
                        cand = j["candidates"][0]
                        return cand.get("output") or cand.get("content") or cand.get("text") or str(cand)
                    if "outputs" in j and j["outputs"]:
                        out = j["outputs"][0]
                        return out.get("content") or out.get("output") or out.get("text") or str(out)
                    if "text" in j:
                        return j["text"]
                return str(j)
            except Exception as e:
                last_err = e
                continue

        raise RuntimeError(f"REST call failed: {last_err}")

    def generate(self, prompt: str, max_output_tokens: int = 512, temperature: float = 0.2) -> str:
        # Try SDK first, then REST fallback
        if self._sdk is not None:
            try:
                return self._call_sdk(prompt, max_output_tokens, temperature)
            except Exception:
                # fallback to REST
                pass
        return self._call_rest(prompt, max_output_tokens, temperature)