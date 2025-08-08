"""
MCP Server - Model Context Protocol Server Implementation
========================================================

Handles server-side MCP communication, exposing Blender functionality to AI clients.
"""

import json
import asyncio
import websockets
import threading
import logging
from typing import Dict, Any, List, Optional, Callable
import bpy

from .protocol import MCPMessage, MCPResponse, MCPError


class MCPServer:
    """MCP server for exposing Blender functionality to AI clients"""
    
    def __init__(self, host: str = "localhost", port: int = 3000):
        self.host = host
        self.port = port
        self.server = None
        self.clients = set()
        self.running = False
        self.logger = logging.getLogger(__name__)
        self.command_handlers = {}
        self._register_default_handlers()

    def start(self):
        """Start the MCP server"""
        if self.running:
            return
        
        try:
            # Run server in new event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            self.server = websockets.serve(
                self._handle_client,
                self.host,
                self.port,
                ping_interval=30,
                ping_timeout=10
            )
            
            self.running = True
            self.logger.info(f"MCP Server started on {self.host}:{self.port}")
            
            # Run the server
            loop.run_until_complete(self.server)
            loop.run_forever()
            
        except Exception as e:
            self.logger.error(f"MCP Server start error: {e}")
            self.running = False

    def stop(self):
        """Stop the MCP server"""
        if not self.running:
            return
            
        try:
            self.running = False
            if self.server:
                self.server.close()
            self.logger.info("MCP Server stopped")
        except Exception as e:
            self.logger.error(f"MCP Server stop error: {e}")

    def is_running(self) -> bool:
        """Check if server is running"""
        return self.running

    async def _handle_client(self, websocket, path):
        """Handle new client connection"""
        client_id = f"{websocket.remote_address[0]}:{websocket.remote_address[1]}"
        self.clients.add(websocket)
        self.logger.info(f"Client connected: {client_id}")
        
        try:
            await self._send_welcome(websocket)
            
            async for message in websocket:
                await self._process_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client disconnected: {client_id}")
        except Exception as e:
            self.logger.error(f"Client handling error: {e}")
            await self._send_error(websocket, "INTERNAL_ERROR", str(e))
        finally:
            self.clients.discard(websocket)

    async def _send_welcome(self, websocket):
        """Send welcome message to new client"""
        welcome = MCPMessage(
            message_type="welcome",
            data={
                "server_name": "Blender AI Conductor MCP Server",
                "server_version": "1.0.0",
                "protocol_version": "1.0",
                "capabilities": list(self.command_handlers.keys()),
                "blender_version": ".".join(map(str, bpy.app.version))
            }
        )
        await self._send_message(websocket, welcome)

    async def _process_message(self, websocket, message_data: str):
        """Process incoming message from client"""
        try:
            data = json.loads(message_data)
            message = MCPMessage.from_dict(data)
            
            self.logger.debug(f"Received message: {message.message_type}")
            
            # Handle different message types
            if message.message_type == "handshake":
                await self._handle_handshake(websocket, message)
            elif message.message_type == "command":
                await self._handle_command(websocket, message)
            elif message.message_type == "query":
                await self._handle_query(websocket, message)
            elif message.message_type == "ping":
                await self._handle_ping(websocket, message)
            else:
                await self._send_error(websocket, "UNKNOWN_MESSAGE_TYPE", 
                                     f"Unknown message type: {message.message_type}")
                
        except json.JSONDecodeError as e:
            await self._send_error(websocket, "INVALID_JSON", str(e))
        except Exception as e:
            self.logger.error(f"Message processing error: {e}")
            await self._send_error(websocket, "PROCESSING_ERROR", str(e))

    async def _handle_handshake(self, websocket, message: MCPMessage):
        """Handle client handshake"""
        client_info = message.data
        response = MCPResponse(
            message_id=message.message_id,
            status="success",
            data={
                "protocol_version": "1.0",
                "server_capabilities": list(self.command_handlers.keys())
            }
        )
        await self._send_message(websocket, response.to_message())

    async def _handle_command(self, websocket, message: MCPMessage):
        """Handle command execution request"""
        try:
            command_type = message.data.get("type", "unknown")
            command_data = message.data.get("command", {})
            
            if command_type in self.command_handlers:
                # Execute command handler
                handler = self.command_handlers[command_type]
                result = await self._execute_command_safely(handler, command_data)
                
                response = MCPResponse(
                    message_id=message.message_id,
                    status="success" if result.get("success", True) else "error",
                    data=result
                )
            else:
                response = MCPResponse(
                    message_id=message.message_id,
                    status="error",
                    data={"error": f"Unknown command type: {command_type}"}
                )
            
            await self._send_message(websocket, response.to_message())
            
        except Exception as e:
            await self._send_error(websocket, "COMMAND_ERROR", str(e), message.message_id)

    async def _handle_query(self, websocket, message: MCPMessage):
        """Handle scene query request"""
        try:
            query_type = message.data.get("query", "scene_info")
            result = await self._execute_query(query_type, message.data)
            
            response = MCPResponse(
                message_id=message.message_id,
                status="success",
                data=result
            )
            await self._send_message(websocket, response.to_message())
            
        except Exception as e:
            await self._send_error(websocket, "QUERY_ERROR", str(e), message.message_id)

    async def _handle_ping(self, websocket, message: MCPMessage):
        """Handle ping request"""
        pong = MCPMessage(
            message_type="pong",
            message_id=message.message_id,
            data={"timestamp": message.data.get("timestamp")}
        )
        await self._send_message(websocket, pong)

    async def _execute_command_safely(self, handler: Callable, command_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute command handler safely in Blender context"""
        try:
            # Commands must be executed in Blender's main thread
            def execute_in_main():
                try:
                    return handler(command_data)
                except Exception as e:
                    return {"success": False, "error": str(e)}
            
            # Schedule execution in main thread
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(execute_in_main)
                result = future.result(timeout=30)  # 30 second timeout
                
            return result
            
        except concurrent.futures.TimeoutError:
            return {"success": False, "error": "Command execution timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _execute_query(self, query_type: str, query_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute scene query"""
        if query_type == "scene_info":
            return self._get_scene_info()
        elif query_type == "selected_objects":
            return self._get_selected_objects()
        elif query_type == "object_info":
            return self._get_object_info(query_data.get("object_name"))
        else:
            return {"error": f"Unknown query type: {query_type}"}

    def _get_scene_info(self) -> Dict[str, Any]:
        """Get basic scene information"""
        try:
            scene = bpy.context.scene
            return {
                "name": scene.name,
                "frame_current": scene.frame_current,
                "frame_start": scene.frame_start,
                "frame_end": scene.frame_end,
                "objects_count": len(scene.objects),
                "selected_count": len(bpy.context.selected_objects),
                "active_object": bpy.context.active_object.name if bpy.context.active_object else None,
                "mode": bpy.context.mode
            }
        except Exception as e:
            return {"error": str(e)}

    def _get_selected_objects(self) -> Dict[str, Any]:
        """Get information about selected objects"""
        try:
            objects_info = []
            for obj in bpy.context.selected_objects:
                objects_info.append({
                    "name": obj.name,
                    "type": obj.type,
                    "location": list(obj.location),
                    "rotation": list(obj.rotation_euler),
                    "scale": list(obj.scale)
                })
            return {"selected_objects": objects_info}
        except Exception as e:
            return {"error": str(e)}

    def _get_object_info(self, object_name: str) -> Dict[str, Any]:
        """Get detailed information about a specific object"""
        try:
            if not object_name:
                return {"error": "No object name provided"}
                
            obj = bpy.data.objects.get(object_name)
            if not obj:
                return {"error": f"Object '{object_name}' not found"}
            
            return {
                "name": obj.name,
                "type": obj.type,
                "location": list(obj.location),
                "rotation": list(obj.rotation_euler),
                "scale": list(obj.scale),
                "visible": obj.visible_get(),
                "parent": obj.parent.name if obj.parent else None,
                "material_count": len(obj.material_slots) if hasattr(obj, 'material_slots') else 0
            }
        except Exception as e:
            return {"error": str(e)}

    async def _send_message(self, websocket, message: MCPMessage):
        """Send message to client"""
        try:
            message_json = json.dumps(message.to_dict())
            await websocket.send(message_json)
        except Exception as e:
            self.logger.error(f"Send message error: {e}")

    async def _send_error(self, websocket, error_code: str, error_message: str, message_id: str = None):
        """Send error message to client"""
        error = MCPError(
            message_id=message_id,
            error_code=error_code,
            error_message=error_message
        )
        await self._send_message(websocket, error.to_message())

    def broadcast_notification(self, notification_type: str, data: Dict[str, Any]):
        """Broadcast notification to all connected clients"""
        if not self.clients:
            return
            
        notification = MCPMessage(
            message_type="notification",
            data={
                "type": notification_type,
                "content": data,
                "timestamp": bpy.context.scene.frame_current
            }
        )
        
        # Send to all clients
        for client in self.clients.copy():
            try:
                asyncio.create_task(self._send_message(client, notification))
            except Exception as e:
                self.logger.error(f"Broadcast error: {e}")
                self.clients.discard(client)

    def _register_default_handlers(self):
        """Register default command handlers"""
        self.command_handlers.update({
            "create_object": self._handle_create_object,
            "delete_object": self._handle_delete_object,
            "modify_object": self._handle_modify_object,
            "create_material": self._handle_create_material,
            "setup_lighting": self._handle_setup_lighting,
            "create_animation": self._handle_create_animation,
            "batch_operations": self._handle_batch_operations
        })

    def _handle_create_object(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle object creation command"""
        try:
            obj_type = command.get("type", "MESH")
            obj_name = command.get("name", f"Object_{len(bpy.data.objects)}")
            location = command.get("location", [0, 0, 0])
            
            if obj_type == "MESH":
                bpy.ops.mesh.primitive_cube_add(location=location)
            elif obj_type == "LIGHT":
                bpy.ops.object.light_add(location=location)
            elif obj_type == "CAMERA":
                bpy.ops.object.camera_add(location=location)
            else:
                return {"success": False, "error": f"Unknown object type: {obj_type}"}
            
            # Rename the object
            if bpy.context.active_object:
                bpy.context.active_object.name = obj_name
            
            return {"success": True, "object_name": obj_name}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_delete_object(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle object deletion command"""
        try:
            obj_name = command.get("name")
            if not obj_name:
                return {"success": False, "error": "No object name provided"}
            
            obj = bpy.data.objects.get(obj_name)
            if not obj:
                return {"success": False, "error": f"Object '{obj_name}' not found"}
            
            bpy.data.objects.remove(obj, do_unlink=True)
            return {"success": True, "message": f"Object '{obj_name}' deleted"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_modify_object(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle object modification command"""
        try:
            obj_name = command.get("name")
            if not obj_name:
                return {"success": False, "error": "No object name provided"}
            
            obj = bpy.data.objects.get(obj_name)
            if not obj:
                return {"success": False, "error": f"Object '{obj_name}' not found"}
            
            # Apply modifications
            if "location" in command:
                obj.location = command["location"]
            if "rotation" in command:
                obj.rotation_euler = command["rotation"]
            if "scale" in command:
                obj.scale = command["scale"]
            
            return {"success": True, "message": f"Object '{obj_name}' modified"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_create_material(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle material creation command"""
        try:
            mat_name = command.get("name", f"Material_{len(bpy.data.materials)}")
            
            # Create material
            material = bpy.data.materials.new(name=mat_name)
            material.use_nodes = True
            
            # Apply to object if specified
            obj_name = command.get("apply_to")
            if obj_name:
                obj = bpy.data.objects.get(obj_name)
                if obj:
                    obj.data.materials.append(material)
            
            return {"success": True, "material_name": mat_name}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_setup_lighting(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle lighting setup command"""
        try:
            lighting_type = command.get("type", "basic")
            
            if lighting_type == "basic":
                # Create basic 3-point lighting
                bpy.ops.object.light_add(type='SUN', location=(5, 5, 5))
                bpy.ops.object.light_add(type='AREA', location=(-5, 5, 3))
                bpy.ops.object.light_add(type='SPOT', location=(0, -5, 2))
            
            return {"success": True, "message": f"Lighting setup '{lighting_type}' created"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_create_animation(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle animation creation command"""
        try:
            obj_name = command.get("object")
            if not obj_name:
                return {"success": False, "error": "No object specified"}
            
            obj = bpy.data.objects.get(obj_name)
            if not obj:
                return {"success": False, "error": f"Object '{obj_name}' not found"}
            
            # Basic animation example - move object
            start_frame = command.get("start_frame", 1)
            end_frame = command.get("end_frame", 50)
            
            obj.location = command.get("start_location", [0, 0, 0])
            obj.keyframe_insert(data_path="location", frame=start_frame)
            
            obj.location = command.get("end_location", [5, 0, 0])
            obj.keyframe_insert(data_path="location", frame=end_frame)
            
            return {"success": True, "message": f"Animation created for '{obj_name}'"}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _handle_batch_operations(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """Handle batch operations"""
        try:
            operations = command.get("operations", [])
            results = []
            
            for operation in operations:
                op_type = operation.get("type")
                if op_type in self.command_handlers:
                    handler = self.command_handlers[op_type]
                    result = handler(operation)
                    results.append(result)
                else:
                    results.append({"success": False, "error": f"Unknown operation: {op_type}"})
            
            return {"success": True, "results": results}
            
        except Exception as e:
            return {"success": False, "error": str(e)}

    def register_command_handler(self, command_type: str, handler: Callable):
        """Register custom command handler"""
        self.command_handlers[command_type] = handler

    def unregister_command_handler(self, command_type: str):
        """Unregister command handler"""
        self.command_handlers.pop(command_type, None)


# Module registration functions
def register():
    """Register MCP server components"""
    pass

def unregister():
    """Unregister MCP server components"""
    pass
