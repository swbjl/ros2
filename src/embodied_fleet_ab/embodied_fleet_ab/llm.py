import json
import os
import urllib.error
import urllib.request
from typing import Any
DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'

def extract_json(text: str) -> Any:
  """从模型输出中尽量取出 JSON 对象。"""
  text = text.strip()

  if text.startswith('```'):
      text = text.strip('`').strip()
      if text.lower().startswith('json'):
          text = text[4:].strip()

  try:
    return json.loads(text)
  except json.JSONDecodeError:
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        return json.loads(text[start:end + 1])
    raise

class DeepSeekClient:
  def __init__(self, model: str = 'deepseek-chat', timeout: int = 60):
    self.model = model
    self.timeout = timeout
    self.url = DEEPSEEK_API_URL
    self.api_key = os.environ.get('DEEPSEEK_API_KEY', '').strip()

  def chat(self, system: str, user: str) -> str:
    if not self.api_key:
      raise RuntimeError(
          'DEEPSEEK_API_KEY 没有设置；请先 export DEEPSEEK_API_KEY=...')
    payload = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': user},
            ],
            'temperature': 0,
            'stream': False,
            'response_format': {'type': 'json_object'},
        }
    req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}',
            },
        )
    try:
      with urllib.request.urlopen(req, timeout=self.timeout) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
      body = exc.read().decode('utf-8', errors='replace')
      raise RuntimeError(
          f'DeepSeek HTTP {exc.code}: {body[:500]}') from exc
    except urllib.error.URLError as exc:
      raise RuntimeError(f'DeepSeek network error: {exc}') from exc

    content = data['choices'][0]['message'].get('content')
    if not content:
        raise RuntimeError(f'DeepSeek returned empty content: {data}')
    return content
     
