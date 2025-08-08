"""
AI Providers - Multiple AI Service Integration
=============================================

Abstraction layer for different AI providers (OpenAI, Anthropic, Ollama, etc.).
"""

import json
import requests
import asyncio
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import logging


class AIProvider(ABC):
    """Abstract base class for AI providers"""
    
    def __init__(self, api_key: str = "", endpoint: str = "", model: str = ""):
        self.api_key = api_key
        self.endpoint = endpoint
        self.model = model
        self.logger = logging.getLogger(__name__)
    
    @abstractmethod
    def generate_response(self, message: str, system_prompt: str = "", max_tokens: int = 4000) -> Optional[str]:
        """Generate AI response to message"""
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """Test connection to AI service"""
        pass
    
    def prepare_blender_context(self, context_info: Dict[str, Any]) -> str:
        """Prepare Blender context information for AI"""
        return f"""
Current Blender Scene Context:
- Objects: {context_info.get('objects_count', 0)}
- Selected: {context_info.get('selected_count', 0)}
- Active Object: {context_info.get('active_object', 'None')}
- Mode: {context_info.get('mode', 'OBJECT')}
- Frame: {context_info.get('frame_current', 1)}

Available Commands:
- create_object: Create meshes, lights, cameras
- modify_object: Transform, scale, rotate objects
- create_material: Create and apply materials
- setup_lighting: Configure scene lighting
- create_animation: Set up keyframes and animations
- batch_operations: Execute multiple commands
- scene_template: Apply pre-built templates

Respond with valid JSON commands only.
"""


class OpenAIProvider(AIProvider):
    """OpenAI GPT provider"""
    
    def __init__(self, api_key: str, model: str = "gpt-4"):
        super().__init__(api_key=api_key, model=model)
        self.endpoint = "https://api.openai.com/v1/chat/completions"
    
    def generate_response(self, message: str, system_prompt: str = "", max_tokens: int = 4000) -> Optional[str]:
        """Generate response using OpenAI API"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": message})
            
            payload = {
                "model": self.model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.7,
                "stream": False
            }
            
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"OpenAI API request failed: {e}")
            return None
        except (KeyError, IndexError) as e:
            self.logger.error(f"OpenAI response parsing error: {e}")
            return None
        except Exception as e:
            self.logger.error(f"OpenAI provider error: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test OpenAI connection"""
        try:
            test_response = self.generate_response("Hello", max_tokens=10)
            return test_response is not None
        except:
            return False


class AnthropicProvider(AIProvider):
    """Anthropic Claude provider"""
    
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        super().__init__(api_key=api_key, model=model)
        self.endpoint = "https://api.anthropic.com/v1/messages"
    
    def generate_response(self, message: str, system_prompt: str = "", max_tokens: int = 4000) -> Optional[str]:
        """Generate response using Anthropic API"""
        try:
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            payload = {
                "model": self.model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": message}]
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result["content"][0]["text"]
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Anthropic API request failed: {e}")
            return None
        except (KeyError, IndexError) as e:
            self.logger.error(f"Anthropic response parsing error: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Anthropic provider error: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test Anthropic connection"""
        try:
            test_response = self.generate_response("Hello", max_tokens=10)
            return test_response is not None
        except:
            return False


class OllamaProvider(AIProvider):
    """Ollama local model provider"""
    
    def __init__(self, endpoint: str = "http://localhost:11434", model: str = "llama2"):
        super().__init__(endpoint=endpoint, model=model)
    
    def generate_response(self, message: str, system_prompt: str = "", max_tokens: int = 4000) -> Optional[str]:
        """Generate response using Ollama API"""
        try:
            url = f"{self.endpoint}/api/generate"
            
            prompt = message
            if system_prompt:
                prompt = f"{system_prompt}\n\nUser: {message}\n\nAssistant:"
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": 0.7
                }
            }
            
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "")
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Ollama API request failed: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Ollama provider error: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test Ollama connection"""
        try:
            url = f"{self.endpoint}/api/tags"
            response = requests.get(url, timeout=10)
            return response.status_code == 200
        except:
            return False


class CustomProvider(AIProvider):
    """Custom API endpoint provider"""
    
    def __init__(self, endpoint: str, api_key: str = "", model: str = ""):
        super().__init__(api_key=api_key, endpoint=endpoint, model=model)
    
    def generate_response(self, message: str, system_prompt: str = "", max_tokens: int = 4000) -> Optional[str]:
        """Generate response using custom endpoint"""
        try:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            payload = {
                "message": message,
                "system_prompt": system_prompt,
                "max_tokens": max_tokens,
                "model": self.model
            }
            
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            # Try common response formats
            return (result.get("response") or 
                   result.get("text") or 
                   result.get("content") or 
                   result.get("message"))
            
        except Exception as e:
            self.logger.error(f"Custom provider error: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test custom endpoint connection"""
        try:
            response = requests.get(self.endpoint, timeout=10)
            return response.status_code in [200, 405]  # 405 might be for POST-only endpoints
        except:
            return False


def get_ai_provider(preferences) -> Optional[AIProvider]:
    """Factory function to get AI provider based on preferences"""
    try:
        provider_type = preferences.ai_provider
        model = preferences.model_name
        
        if provider_type == 'OPENAI':
            api_key = preferences.openai_api_key
            if not api_key:
                return None
            return OpenAIProvider(api_key=api_key, model=model)
        
        elif provider_type == 'ANTHROPIC':
            api_key = preferences.anthropic_api_key
            if not api_key:
                return None
            return AnthropicProvider(api_key=api_key, model=model)
        
        elif provider_type == 'OLLAMA':
            endpoint = preferences.ollama_endpoint
            return OllamaProvider(endpoint=endpoint, model=model)
        
        elif provider_type == 'CUSTOM':
            endpoint = preferences.custom_endpoint
            if not endpoint:
                return None
            return CustomProvider(endpoint=endpoint, model=model)
        
        return None
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Provider creation error: {e}")
        return None


class AIProviderManager:
    """Manager for AI provider instances"""
    
    def __init__(self):
        self.providers = {}
        self.active_provider = None
    
    def register_provider(self, name: str, provider: AIProvider):
        """Register an AI provider"""
        self.providers[name] = provider
    
    def set_active_provider(self, name: str):
        """Set the active AI provider"""
        if name in self.providers:
            self.active_provider = self.providers[name]
            return True
        return False
    
    def get_active_provider(self) -> Optional[AIProvider]:
        """Get the currently active provider"""
        return self.active_provider
    
    def list_providers(self) -> List[str]:
        """List all registered providers"""
        return list(self.providers.keys())
    
    def test_all_providers(self) -> Dict[str, bool]:
        """Test connection for all providers"""
        results = {}
        for name, provider in self.providers.items():
            results[name] = provider.test_connection()
        return results


# Global provider manager instance
provider_manager = AIProviderManager()


def register():
    """Register AI provider components"""
    # Register default providers
    logging.basicConfig(level=logging.INFO)

def unregister():
    """Unregister AI provider components"""
    provider_manager.providers.clear()
    provider_manager.active_provider = None
