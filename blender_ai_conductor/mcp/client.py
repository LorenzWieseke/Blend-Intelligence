"""
MCP Client - Model Context Protocol Client Implementation
========================================================

Handles client-side MCP communication with external AI services.
"""

import json
import asyncio
import websockets
import threading
import time
from typing import Optional, Dict, Any, Callable
import logging

from .protocol import MCPMessage, MCPResponse, MCPError


class MCPClient:
    """MCP client for connecting to AI services"""
    
    def __init__(self, endpoint: str, timeout: float = 30.0):
        self.endpoint = endpoint
        self.timeout = timeout
        self.websocket = None
        self.connected = False
        self.message_id = 0
        self.pending_responses = {}
        self.message_handlers = {}
        self.logger = logging.getLogger(__name__)
        self._loop = None
        self._thread = None
        
        # Event handlers
        self.on_connect: Optional[Callable] = None
        self.on_disconnect: Optional[Callable] = None
        self.on_message: Optional[Callable] = None
        self.on_error: Optional[Callable] = None

    def connect(self) -> bool:
        """Connect to MCP endpoint"""
        try:
            if self.connected:
                return True
                
            # Start connection in background thread
            self._thread = threading.Thread(target=self._run_client, daemon=True)
            self._thread.start()
            
            # Wait for connection with timeout
            start_time = time.time()
            while not self.connected and (time.time() - start_time) < self.timeout:
                time.sleep(0.1)
            
            return self.connected
            
        except Exception as e:
            self.logger.error(f"MCP client connection failed: {e}")
            if self.on_error:
                self.on_error(str(e))
            return False

    def disconnect(self):
        """Disconnect from MCP endpoint"""
        try:
            self.connected = False
            if self.websocket:
                asyncio.create_task(self.websocket.close())
            
            if self.on_disconnect:
                self.on_disconnect()
                
        except Exception as e:
            self.logger.error(f"MCP client disconnect error: {e}")

    def _run_client(self):
        """Run client event loop in background thread"""
        try:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(self._client_loop())
        except Exception as e:
            self.logger.error(f"MCP client loop error: {e}")

    async def _client_loop(self):
        """Main client connection loop"""
        try:
            async with websockets.connect(self.endpoint) as websocket:
                self.websocket = websocket
                self.connected = True
                
                if self.on_connect:
                    self.on_connect()
                
                # Send handshake
                await self._send_handshake()
                
                # Message handling loop
                async for message in websocket:
                    await self._handle_message(message)
                    
        except websockets.exceptions.ConnectionClosed:
            self.logger.info("MCP connection closed")
        except Exception as e:
            self.logger.error(f"MCP client error: {e}")
            if self.on_error:
                self.on_error(str(e))
        finally:
            self.connected = False

    async def _send_handshake(self):
        """Send initial handshake to establish protocol version"""
        handshake = MCPMessage(
            message_type="handshake",
            data={
                "protocol_version": "1.0",
                "client_name": "Blender AI Conductor",
                "client_version": "1.0.0",
                "capabilities": [
                    "scene_control",
                    "object_manipulation", 
                    "material_creation",
                    "animation_control",
                    "batch_operations"
                ]
            }
        )
        await self._send_message(handshake)

    async def _handle_message(self, message_data: str):
        """Handle incoming MCP message"""
        try:
            data = json.loads(message_data)
            message = MCPMessage.from_dict(data)
            
            # Handle response to pending request
            if message.message_id in self.pending_responses:
                future = self.pending_responses.pop(message.message_id)
                if not future.cancelled():
                    future.set_result(message)
                return
            
            # Handle specific message types
            if message.message_type == "response":
                await self._handle_response(message)
            elif message.message_type == "notification":
                await self._handle_notification(message)
            elif message.message_type == "error":
                await self._handle_error(message)
            
            # Call general message handler
            if self.on_message:
                self.on_message(message)
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in MCP message: {e}")
        except Exception as e:
            self.logger.error(f"Message handling error: {e}")

    async def _handle_response(self, message: MCPMessage):
        """Handle response messages"""
        if "status" in message.data:
            status = message.data["status"]
            if status == "success":
                self.logger.debug(f"Command executed successfully: {message.data.get('result', '')}")
            elif status == "error":
                self.logger.error(f"Command failed: {message.data.get('error', 'Unknown error')}")

    async def _handle_notification(self, message: MCPMessage):
        """Handle notification messages"""
        notification_type = message.data.get("type", "unknown")
        content = message.data.get("content", "")
        self.logger.info(f"MCP Notification [{notification_type}]: {content}")

    async def _handle_error(self, message: MCPMessage):
        """Handle error messages"""
        error_code = message.data.get("code", "unknown")
        error_message = message.data.get("message", "Unknown error")
        self.logger.error(f"MCP Error [{error_code}]: {error_message}")

    async def _send_message(self, message: MCPMessage):
        """Send message via websocket"""
        if not self.connected or not self.websocket:
            raise ConnectionError("Not connected to MCP endpoint")
        
        message.message_id = self._generate_message_id()
        message_json = json.dumps(message.to_dict())
        await self.websocket.send(message_json)

    def send_message(self, message_data: str) -> Optional[str]:
        """Send message synchronously (thread-safe)"""
        if not self.connected:
            return None
            
        try:
            # Create message
            message = MCPMessage(
                message_type="command",
                data=json.loads(message_data) if isinstance(message_data, str) else message_data
            )
            
            # Send and wait for response
            future = asyncio.run_coroutine_threadsafe(
                self._send_and_wait(message), 
                self._loop
            )
            
            response = future.result(timeout=self.timeout)
            if response and response.data:
                return json.dumps(response.data)
            
        except Exception as e:
            self.logger.error(f"Send message error: {e}")
        
        return None

    async def _send_and_wait(self, message: MCPMessage) -> Optional[MCPMessage]:
        """Send message and wait for response"""
        message_id = self._generate_message_id()
        message.message_id = message_id
        
        # Create future for response
        future = asyncio.Future()
        self.pending_responses[message_id] = future
        
        try:
            # Send message
            await self._send_message(message)
            
            # Wait for response
            response = await asyncio.wait_for(future, timeout=self.timeout)
            return response
            
        except asyncio.TimeoutError:
            self.logger.error(f"Message timeout: {message_id}")
            self.pending_responses.pop(message_id, None)
            return None
        except Exception as e:
            self.logger.error(f"Send and wait error: {e}")
            self.pending_responses.pop(message_id, None)
            return None

    def send_command(self, command: Dict[str, Any]) -> Optional[str]:
        """Send Blender command via MCP"""
        return self.send_message(json.dumps({
            "type": "blender_command",
            "command": command
        }))

    def query_scene(self, query: str) -> Optional[Dict[str, Any]]:
        """Query current scene state"""
        response = self.send_message(json.dumps({
            "type": "scene_query", 
            "query": query
        }))
        
        if response:
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                pass
        return None

    def is_connected(self) -> bool:
        """Check if client is connected"""
        return self.connected

    def _generate_message_id(self) -> str:
        """Generate unique message ID"""
        self.message_id += 1
        return f"msg_{self.message_id}_{int(time.time() * 1000)}"

    def add_message_handler(self, message_type: str, handler: Callable):
        """Add custom message handler"""
        if message_type not in self.message_handlers:
            self.message_handlers[message_type] = []
        self.message_handlers[message_type].append(handler)

    def remove_message_handler(self, message_type: str, handler: Callable):
        """Remove message handler"""
        if message_type in self.message_handlers:
            try:
                self.message_handlers[message_type].remove(handler)
            except ValueError:
                pass


# Module registration functions
def register():
    """Register MCP client components"""
    # Set up logging
    logging.basicConfig(level=logging.INFO)

def unregister():
    """Unregister MCP client components"""
    pass
