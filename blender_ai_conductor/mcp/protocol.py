"""
MCP Protocol - Model Context Protocol Message Definitions
========================================================

Protocol definitions and message structures for MCP communication.
"""

import json
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class MCPMessage:
    """Base MCP message structure"""
    message_type: str
    data: Dict[str, Any]
    message_id: Optional[str] = None
    timestamp: Optional[float] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert message to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MCPMessage':
        """Create message from dictionary"""
        return cls(**data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'MCPMessage':
        """Create message from JSON string"""
        data = json.loads(json_str)
        return cls.from_dict(data)


@dataclass
class MCPResponse(MCPMessage):
    """MCP response message"""
    status: str = "success"
    
    def __init__(self, message_id: str = None, status: str = "success", data: Dict[str, Any] = None):
        super().__init__(
            message_type="response",
            message_id=message_id,
            data=data or {}
        )
        self.status = status
        self.data["status"] = status
    
    def to_message(self) -> MCPMessage:
        """Convert to base MCPMessage"""
        return MCPMessage(
            message_type=self.message_type,
            message_id=self.message_id,
            data=self.data,
            timestamp=self.timestamp
        )


@dataclass
class MCPError(MCPMessage):
    """MCP error message"""
    error_code: str = "UNKNOWN_ERROR"
    error_message: str = "An unknown error occurred"
    
    def __init__(self, message_id: str = None, error_code: str = "UNKNOWN_ERROR", error_message: str = "An unknown error occurred"):
        super().__init__(
            message_type="error",
            message_id=message_id,
            data={
                "code": error_code,
                "message": error_message
            }
        )
        self.error_code = error_code
        self.error_message = error_message
    
    def to_message(self) -> MCPMessage:
        """Convert to base MCPMessage"""
        return MCPMessage(
            message_type=self.message_type,
            message_id=self.message_id,
            data=self.data,
            timestamp=self.timestamp
        )


class MCPProtocolValidator:
    """Validator for MCP protocol messages"""
    
    REQUIRED_FIELDS = {
        "handshake": ["protocol_version", "client_name"],
        "command": ["type", "command"],
        "query": ["query"],
        "response": ["status"],
        "error": ["code", "message"],
        "notification": ["type", "content"]
    }
    
    @classmethod
    def validate_message(cls, message: MCPMessage) -> tuple[bool, str]:
        """Validate MCP message structure"""
        try:
            # Check message type
            if not message.message_type:
                return False, "Missing message_type"
            
            # Check required fields for message type
            required_fields = cls.REQUIRED_FIELDS.get(message.message_type, [])
            for field in required_fields:
                if field not in message.data:
                    return False, f"Missing required field: {field}"
            
            # Message type specific validation
            if message.message_type == "handshake":
                return cls._validate_handshake(message)
            elif message.message_type == "command":
                return cls._validate_command(message)
            elif message.message_type == "query":
                return cls._validate_query(message)
            elif message.message_type == "response":
                return cls._validate_response(message)
            
            return True, ""
            
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    @classmethod
    def _validate_handshake(cls, message: MCPMessage) -> tuple[bool, str]:
        """Validate handshake message"""
        data = message.data
        
        # Check protocol version
        protocol_version = data.get("protocol_version")
        if not protocol_version or protocol_version != "1.0":
            return False, "Unsupported protocol version"
        
        # Check client name
        client_name = data.get("client_name")
        if not client_name or not isinstance(client_name, str):
            return False, "Invalid client name"
        
        return True, ""
    
    @classmethod
    def _validate_command(cls, message: MCPMessage) -> tuple[bool, str]:
        """Validate command message"""
        data = message.data
        
        # Check command type
        command_type = data.get("type")
        if not command_type or not isinstance(command_type, str):
            return False, "Invalid command type"
        
        # Check command data
        command_data = data.get("command")
        if not isinstance(command_data, dict):
            return False, "Invalid command data"
        
        return True, ""
    
    @classmethod
    def _validate_query(cls, message: MCPMessage) -> tuple[bool, str]:
        """Validate query message"""
        data = message.data
        
        # Check query field
        query = data.get("query")
        if not query or not isinstance(query, str):
            return False, "Invalid query"
        
        return True, ""
    
    @classmethod
    def _validate_response(cls, message: MCPMessage) -> tuple[bool, str]:
        """Validate response message"""
        data = message.data
        
        # Check status
        status = data.get("status")
        if status not in ["success", "error"]:
            return False, "Invalid status"
        
        return True, ""


class MCPCommandBuilder:
    """Builder class for constructing MCP commands"""
    
    @staticmethod
    def create_object_command(obj_type: str, name: str = None, location: list = None, **kwargs) -> MCPMessage:
        """Build create object command"""
        command_data = {
            "type": obj_type,
            **kwargs
        }
        
        if name:
            command_data["name"] = name
        if location:
            command_data["location"] = location
        
        return MCPMessage(
            message_type="command",
            data={
                "type": "create_object",
                "command": command_data
            }
        )
    
    @staticmethod
    def modify_object_command(name: str, **modifications) -> MCPMessage:
        """Build modify object command"""
        return MCPMessage(
            message_type="command",
            data={
                "type": "modify_object",
                "command": {
                    "name": name,
                    **modifications
                }
            }
        )
    
    @staticmethod
    def create_material_command(name: str, apply_to: str = None, **properties) -> MCPMessage:
        """Build create material command"""
        command_data = {
            "name": name,
            **properties
        }
        
        if apply_to:
            command_data["apply_to"] = apply_to
        
        return MCPMessage(
            message_type="command",
            data={
                "type": "create_material",
                "command": command_data
            }
        )
    
    @staticmethod
    def batch_command(operations: list) -> MCPMessage:
        """Build batch operations command"""
        return MCPMessage(
            message_type="command",
            data={
                "type": "batch_operations",
                "command": {
                    "operations": operations
                }
            }
        )
    
    @staticmethod
    def scene_query(query: str, **params) -> MCPMessage:
        """Build scene query"""
        return MCPMessage(
            message_type="query",
            data={
                "query": query,
                **params
            }
        )
    
    @staticmethod
    def handshake(client_name: str, client_version: str = "1.0.0", capabilities: list = None) -> MCPMessage:
        """Build handshake message"""
        return MCPMessage(
            message_type="handshake",
            data={
                "protocol_version": "1.0",
                "client_name": client_name,
                "client_version": client_version,
                "capabilities": capabilities or []
            }
        )


class MCPEventDispatcher:
    """Event dispatcher for MCP protocol events"""
    
    def __init__(self):
        self.event_handlers = {}
    
    def register_handler(self, event_type: str, handler):
        """Register event handler"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
    
    def unregister_handler(self, event_type: str, handler):
        """Unregister event handler"""
        if event_type in self.event_handlers:
            try:
                self.event_handlers[event_type].remove(handler)
            except ValueError:
                pass
    
    def dispatch_event(self, event_type: str, data: Any):
        """Dispatch event to registered handlers"""
        handlers = self.event_handlers.get(event_type, [])
        for handler in handlers:
            try:
                handler(data)
            except Exception as e:
                print(f"Error in event handler: {e}")


# Protocol constants
MCP_PROTOCOL_VERSION = "1.0"
MCP_DEFAULT_TIMEOUT = 30.0

MCP_MESSAGE_TYPES = [
    "handshake",
    "command", 
    "query",
    "response",
    "error",
    "notification",
    "ping",
    "pong"
]

MCP_COMMAND_TYPES = [
    "create_object",
    "delete_object",
    "modify_object",
    "create_material",
    "setup_lighting",
    "create_animation",
    "batch_operations",
    "scene_template"
]

MCP_QUERY_TYPES = [
    "scene_info",
    "selected_objects",
    "object_info",
    "material_info",
    "render_settings"
]

MCP_ERROR_CODES = {
    "UNKNOWN_ERROR": "An unknown error occurred",
    "INVALID_JSON": "Invalid JSON format",
    "UNKNOWN_MESSAGE_TYPE": "Unknown message type",
    "MISSING_FIELD": "Required field missing",
    "INVALID_COMMAND": "Invalid command",
    "COMMAND_FAILED": "Command execution failed",
    "TIMEOUT": "Operation timed out",
    "CONNECTION_ERROR": "Connection error",
    "PROTOCOL_ERROR": "Protocol error"
}


# Module registration functions
def register():
    """Register MCP protocol components"""
    pass

def unregister():
    """Unregister MCP protocol components"""
    pass
