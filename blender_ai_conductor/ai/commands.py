"""
AI Commands - Command Processing and Validation
==============================================

Handles processing, validation, and execution of AI-generated commands.
"""

import bpy
import json
import traceback
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
import logging

from ..utils.validation import CommandValidator
from ..utils.scene_utils import SceneManager


@dataclass
class CommandResult:
    """Result of command execution"""
    success: bool
    message: Optional[str] = None
    error: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class CommandProcessor:
    """Processes and executes AI-generated commands"""
    
    def __init__(self, context, scene_context):
        self.context = context
        self.scene_context = scene_context
        self.scene_manager = SceneManager(context)
        self.validator = CommandValidator()
        self.logger = logging.getLogger(__name__)
        
        # Register command handlers
        self.command_handlers = {
            'create_object': self._handle_create_object,
            'modify_object': self._handle_modify_object,
            'delete_object': self._handle_delete_object,
            'create_material': self._handle_create_material,
            'apply_material': self._handle_apply_material,
            'setup_lighting': self._handle_setup_lighting,
            'create_animation': self._handle_create_animation,
            'batch_operations': self._handle_batch_operations,
            'scene_template': self._handle_scene_template,
            'camera_setup': self._handle_camera_setup,
            'render_settings': self._handle_render_settings,
            'modifier_add': self._handle_modifier_add,
            'create_scene': self._handle_create_scene
        }
    
    def execute_command(self, command: Dict[str, Any]) -> CommandResult:
        """Execute a single AI command"""
        try:
            # Validate command structure
            if not self.validator.validate_command_structure(command):
                return CommandResult(
                    success=False,
                    error="Invalid command structure"
                )
            
            action = command.get('action', '')
            description = command.get('description', '')
            parameters = command.get('parameters', {})
            
            self.logger.info(f"Executing command: {action} - {description}")
            
            # Get command handler
            handler = self.command_handlers.get(action)
            if not handler:
                return CommandResult(
                    success=False,
                    error=f"Unknown command action: {action}"
                )
            
            # Execute command handler
            result = handler(parameters)
            
            if result.success:
                self.logger.info(f"Command executed successfully: {description}")
            else:
                self.logger.error(f"Command failed: {result.error}")
            
            return result
            
        except Exception as e:
            error_msg = f"Command execution error: {str(e)}"
            self.logger.error(f"{error_msg}\n{traceback.format_exc()}")
            return CommandResult(success=False, error=error_msg)
    
    def execute_batch_commands(self, commands: List[Dict[str, Any]]) -> List[CommandResult]:
        """Execute multiple commands in sequence"""
        results = []
        
        for i, command in enumerate(commands):
            try:
                result = self.execute_command(command)
                results.append(result)
                
                # Stop on error if configured
                if not result.success and self.scene_context.stop_on_error:
                    self.logger.warning(f"Stopping batch execution at command {i+1} due to error")
                    break
                    
            except Exception as e:
                error_result = CommandResult(
                    success=False,
                    error=f"Batch command {i+1} error: {str(e)}"
                )
                results.append(error_result)
                break
        
        return results
    
    def _handle_create_object(self, params: Dict[str, Any]) -> CommandResult:
        """Handle object creation command"""
        try:
            obj_type = params.get('type', 'MESH').upper()
            name = params.get('name', f'AI_Object_{len(bpy.data.objects)}')
            location = params.get('location', [0, 0, 0])
            rotation = params.get('rotation', [0, 0, 0])
            scale = params.get('scale', [1, 1, 1])
            
            # Create object based on type
            if obj_type == 'CUBE':
                bpy.ops.mesh.primitive_cube_add(location=location)
            elif obj_type == 'SPHERE':
                bpy.ops.mesh.primitive_uv_sphere_add(location=location)
            elif obj_type == 'CYLINDER':
                bpy.ops.mesh.primitive_cylinder_add(location=location)
            elif obj_type == 'PLANE':
                bpy.ops.mesh.primitive_plane_add(location=location)
            elif obj_type == 'LIGHT':
                light_type = params.get('light_type', 'POINT')
                bpy.ops.object.light_add(type=light_type, location=location)
            elif obj_type == 'CAMERA':
                bpy.ops.object.camera_add(location=location)
            elif obj_type == 'EMPTY':
                bpy.ops.object.empty_add(location=location)
            else:
                return CommandResult(success=False, error=f"Unknown object type: {obj_type}")
            
            # Configure the created object
            if bpy.context.active_object:
                obj = bpy.context.active_object
                obj.name = name
                obj.rotation_euler = rotation
                obj.scale = scale
                
                # Apply additional parameters
                if 'size' in params and obj_type in ['CUBE', 'PLANE']:
                    bpy.ops.transform.resize(value=[params['size']] * 3)
                
                if 'energy' in params and obj_type == 'LIGHT':
                    obj.data.energy = params['energy']
                
                return CommandResult(
                    success=True,
                    message=f"Created {obj_type.lower()} '{name}' at {location}",
                    data={'object_name': name, 'object_type': obj_type}
                )
            else:
                return CommandResult(success=False, error="Failed to create object")
                
        except Exception as e:
            return CommandResult(success=False, error=f"Object creation failed: {str(e)}")
    
    def _handle_modify_object(self, params: Dict[str, Any]) -> CommandResult:
        """Handle object modification command"""
        try:
            name = params.get('name')
            if not name:
                # Use active object if no name specified
                obj = bpy.context.active_object
            else:
                obj = bpy.data.objects.get(name)
            
            if not obj:
                return CommandResult(success=False, error=f"Object '{name}' not found")
            
            # Apply modifications
            modified = []
            
            if 'location' in params:
                obj.location = params['location']
                modified.append('location')
            
            if 'rotation' in params:
                obj.rotation_euler = params['rotation']
                modified.append('rotation')
            
            if 'scale' in params:
                obj.scale = params['scale']
                modified.append('scale')
            
            if 'name' in params and params['name'] != obj.name:
                old_name = obj.name
                obj.name = params['name']
                modified.append(f'name ({old_name} -> {obj.name})')
            
            return CommandResult(
                success=True,
                message=f"Modified object '{obj.name}': {', '.join(modified)}",
                data={'object_name': obj.name, 'modifications': modified}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Object modification failed: {str(e)}")
    
    def _handle_delete_object(self, params: Dict[str, Any]) -> CommandResult:
        """Handle object deletion command"""
        try:
            name = params.get('name')
            if not name:
                return CommandResult(success=False, error="Object name required for deletion")
            
            obj = bpy.data.objects.get(name)
            if not obj:
                return CommandResult(success=False, error=f"Object '{name}' not found")
            
            # Remove object
            bpy.data.objects.remove(obj, do_unlink=True)
            
            return CommandResult(
                success=True,
                message=f"Deleted object '{name}'",
                data={'deleted_object': name}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Object deletion failed: {str(e)}")
    
    def _handle_create_material(self, params: Dict[str, Any]) -> CommandResult:
        """Handle material creation command"""
        try:
            name = params.get('name', f'AI_Material_{len(bpy.data.materials)}')
            
            # Create material
            material = bpy.data.materials.new(name=name)
            material.use_nodes = True
            
            # Get material nodes
            nodes = material.node_tree.nodes
            links = material.node_tree.links
            
            # Clear default nodes
            nodes.clear()
            
            # Add essential nodes
            output = nodes.new(type='ShaderNodeOutputMaterial')
            principled = nodes.new(type='ShaderNodeBsdfPrincipled')
            
            # Link nodes
            links.new(principled.outputs['BSDF'], output.inputs['Surface'])
            
            # Set material properties
            if 'base_color' in params:
                principled.inputs['Base Color'].default_value = params['base_color'] + [1.0]
            
            if 'metallic' in params:
                principled.inputs['Metallic'].default_value = params['metallic']
            
            if 'roughness' in params:
                principled.inputs['Roughness'].default_value = params['roughness']
            
            if 'emission' in params:
                principled.inputs['Emission'].default_value = params['emission'] + [1.0]
            
            # Position nodes
            output.location = (400, 0)
            principled.location = (0, 0)
            
            return CommandResult(
                success=True,
                message=f"Created material '{name}'",
                data={'material_name': name}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Material creation failed: {str(e)}")
    
    def _handle_apply_material(self, params: Dict[str, Any]) -> CommandResult:
        """Handle material application command"""
        try:
            material_name = params.get('material')
            object_name = params.get('object')
            
            if not material_name:
                return CommandResult(success=False, error="Material name required")
            
            material = bpy.data.materials.get(material_name)
            if not material:
                return CommandResult(success=False, error=f"Material '{material_name}' not found")
            
            # Get target object
            if object_name:
                obj = bpy.data.objects.get(object_name)
            else:
                obj = bpy.context.active_object
            
            if not obj:
                return CommandResult(success=False, error="No target object found")
            
            # Apply material
            if not obj.data.materials:
                obj.data.materials.append(material)
            else:
                obj.data.materials[0] = material
            
            return CommandResult(
                success=True,
                message=f"Applied material '{material_name}' to '{obj.name}'",
                data={'material': material_name, 'object': obj.name}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Material application failed: {str(e)}")
    
    def _handle_setup_lighting(self, params: Dict[str, Any]) -> CommandResult:
        """Handle lighting setup command"""
        try:
            lighting_type = params.get('type', 'basic').lower()
            
            if lighting_type == 'basic':
                return self._create_basic_lighting(params)
            elif lighting_type == 'three_point':
                return self._create_three_point_lighting(params)
            elif lighting_type == 'studio':
                return self._create_studio_lighting(params)
            elif lighting_type == 'hdri':
                return self._setup_hdri_lighting(params)
            else:
                return CommandResult(success=False, error=f"Unknown lighting type: {lighting_type}")
                
        except Exception as e:
            return CommandResult(success=False, error=f"Lighting setup failed: {str(e)}")
    
    def _create_basic_lighting(self, params: Dict[str, Any]) -> CommandResult:
        """Create basic lighting setup"""
        try:
            # Key light
            bpy.ops.object.light_add(type='SUN', location=(5, 5, 5))
            key_light = bpy.context.active_object
            key_light.name = "Key_Light"
            key_light.data.energy = params.get('key_energy', 5.0)
            
            # Fill light
            bpy.ops.object.light_add(type='AREA', location=(-3, 3, 3))
            fill_light = bpy.context.active_object
            fill_light.name = "Fill_Light" 
            fill_light.data.energy = params.get('fill_energy', 3.0)
            
            return CommandResult(
                success=True,
                message="Created basic lighting setup",
                data={'lights': ['Key_Light', 'Fill_Light']}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Basic lighting creation failed: {str(e)}")
    
    def _handle_create_animation(self, params: Dict[str, Any]) -> CommandResult:
        """Handle animation creation command"""
        try:
            object_name = params.get('object')
            if not object_name:
                obj = bpy.context.active_object
            else:
                obj = bpy.data.objects.get(object_name)
            
            if not obj:
                return CommandResult(success=False, error="No object found for animation")
            
            # Animation parameters
            start_frame = params.get('start_frame', 1)
            end_frame = params.get('end_frame', 50)
            animation_type = params.get('type', 'location').lower()
            
            # Set keyframes based on animation type
            if animation_type == 'location':
                start_loc = params.get('start_location', list(obj.location))
                end_loc = params.get('end_location', [obj.location[0] + 5, obj.location[1], obj.location[2]])
                
                bpy.context.scene.frame_set(start_frame)
                obj.location = start_loc
                obj.keyframe_insert(data_path="location")
                
                bpy.context.scene.frame_set(end_frame)
                obj.location = end_loc
                obj.keyframe_insert(data_path="location")
                
            elif animation_type == 'rotation':
                start_rot = params.get('start_rotation', [0, 0, 0])
                end_rot = params.get('end_rotation', [0, 0, 6.28])  # Full rotation
                
                bpy.context.scene.frame_set(start_frame)
                obj.rotation_euler = start_rot
                obj.keyframe_insert(data_path="rotation_euler")
                
                bpy.context.scene.frame_set(end_frame)
                obj.rotation_euler = end_rot
                obj.keyframe_insert(data_path="rotation_euler")
            
            return CommandResult(
                success=True,
                message=f"Created {animation_type} animation for '{obj.name}'",
                data={'object': obj.name, 'type': animation_type, 'frames': [start_frame, end_frame]}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Animation creation failed: {str(e)}")
    
    def _handle_batch_operations(self, params: Dict[str, Any]) -> CommandResult:
        """Handle batch operations command"""
        try:
            operations = params.get('operations', [])
            if not operations:
                return CommandResult(success=False, error="No operations specified")
            
            results = self.execute_batch_commands(operations)
            
            # Summarize results
            successful = sum(1 for r in results if r.success)
            failed = len(results) - successful
            
            return CommandResult(
                success=successful > 0,
                message=f"Batch operations completed: {successful} succeeded, {failed} failed",
                data={'results': [{'success': r.success, 'message': r.message, 'error': r.error} for r in results]}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Batch operations failed: {str(e)}")
    
    def _handle_scene_template(self, params: Dict[str, Any]) -> CommandResult:
        """Handle scene template command"""
        try:
            template_name = params.get('template', 'basic')
            
            from ..templates.scene_templates import load_template
            result = load_template(template_name, self.context)
            
            if result:
                return CommandResult(
                    success=True,
                    message=f"Applied scene template: {template_name}",
                    data={'template': template_name}
                )
            else:
                return CommandResult(success=False, error=f"Failed to load template: {template_name}")
                
        except Exception as e:
            return CommandResult(success=False, error=f"Scene template failed: {str(e)}")
    
    def _handle_camera_setup(self, params: Dict[str, Any]) -> CommandResult:
        """Handle camera setup command"""
        try:
            # Create or get camera
            if 'name' in params:
                camera = bpy.data.objects.get(params['name'])
                if not camera:
                    bpy.ops.object.camera_add()
                    camera = bpy.context.active_object
                    camera.name = params['name']
            else:
                bpy.ops.object.camera_add()
                camera = bpy.context.active_object
                camera.name = "AI_Camera"
            
            # Set camera properties
            if 'location' in params:
                camera.location = params['location']
            
            if 'rotation' in params:
                camera.rotation_euler = params['rotation']
            
            if 'focal_length' in params:
                camera.data.lens = params['focal_length']
            
            # Set as active camera
            if params.get('set_active', True):
                bpy.context.scene.camera = camera
            
            return CommandResult(
                success=True,
                message=f"Camera setup completed: {camera.name}",
                data={'camera_name': camera.name}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Camera setup failed: {str(e)}")
    
    def _handle_render_settings(self, params: Dict[str, Any]) -> CommandResult:
        """Handle render settings command"""
        try:
            render = bpy.context.scene.render
            
            # Set render settings
            if 'resolution_x' in params:
                render.resolution_x = params['resolution_x']
            if 'resolution_y' in params:
                render.resolution_y = params['resolution_y']
            if 'samples' in params and hasattr(bpy.context.scene, 'cycles'):
                bpy.context.scene.cycles.samples = params['samples']
            if 'engine' in params:
                bpy.context.scene.render.engine = params['engine']
            
            return CommandResult(
                success=True,
                message="Render settings updated",
                data={'settings': params}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Render settings failed: {str(e)}")
    
    def _handle_modifier_add(self, params: Dict[str, Any]) -> CommandResult:
        """Handle modifier addition command"""
        try:
            object_name = params.get('object')
            modifier_type = params.get('type', 'SUBDIVISION_SURFACE')
            
            if object_name:
                obj = bpy.data.objects.get(object_name)
            else:
                obj = bpy.context.active_object
            
            if not obj:
                return CommandResult(success=False, error="No object found for modifier")
            
            # Add modifier
            modifier = obj.modifiers.new(name=modifier_type, type=modifier_type)
            
            # Configure modifier based on type and parameters
            if modifier_type == 'SUBDIVISION_SURFACE':
                if 'levels' in params:
                    modifier.levels = params['levels']
            elif modifier_type == 'ARRAY':
                if 'count' in params:
                    modifier.count = params['count']
            
            return CommandResult(
                success=True,
                message=f"Added {modifier_type} modifier to '{obj.name}'",
                data={'object': obj.name, 'modifier': modifier_type}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Modifier addition failed: {str(e)}")
    
    def _handle_create_scene(self, params: Dict[str, Any]) -> CommandResult:
        """Handle complete scene creation command"""
        try:
            scene_type = params.get('type', 'basic')
            description = params.get('description', 'AI generated scene')
            
            # Clear existing scene if requested
            if params.get('clear_scene', False):
                bpy.ops.object.select_all(action='SELECT')
                bpy.ops.object.delete(use_global=False)
            
            # Create scene based on type
            if scene_type == 'room':
                return self._create_room_scene(params)
            elif scene_type == 'product_showcase':
                return self._create_product_scene(params)
            elif scene_type == 'landscape':
                return self._create_landscape_scene(params)
            else:
                return self._create_basic_scene(params)
                
        except Exception as e:
            return CommandResult(success=False, error=f"Scene creation failed: {str(e)}")
    
    def _create_basic_scene(self, params: Dict[str, Any]) -> CommandResult:
        """Create a basic scene with objects and lighting"""
        try:
            # Add ground plane
            bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
            ground = bpy.context.active_object
            ground.name = "Ground"
            
            # Add some basic objects
            bpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))
            cube = bpy.context.active_object
            cube.name = "Cube"
            
            bpy.ops.mesh.primitive_uv_sphere_add(location=(3, 0, 1))
            sphere = bpy.context.active_object
            sphere.name = "Sphere"
            
            # Add basic lighting
            self._create_basic_lighting(params)
            
            # Add camera
            bpy.ops.object.camera_add(location=(7, -7, 5))
            camera = bpy.context.active_object
            camera.rotation_euler = (1.1, 0, 0.785)  # Point at scene
            bpy.context.scene.camera = camera
            
            return CommandResult(
                success=True,
                message="Created basic scene with objects, lighting, and camera",
                data={'objects': ['Ground', 'Cube', 'Sphere'], 'lights': ['Key_Light', 'Fill_Light']}
            )
            
        except Exception as e:
            return CommandResult(success=False, error=f"Basic scene creation failed: {str(e)}")


# Register classes and functions
def register():
    """Register command processing components"""
    logging.basicConfig(level=logging.INFO)

def unregister():
    """Unregister command processing components"""
    pass
