"""
Scene Utils - Scene Manipulation Utilities
==========================================

Utilities for scene state management, backup/restore, and common operations.
"""

import bpy
import json
import pickle
import tempfile
import os
from typing import Dict, Any, List, Optional, Tuple
from mathutils import Vector, Matrix
import logging


class SceneStateManager:
    """Manages scene state for undo/redo and backup operations"""
    
    def __init__(self):
        self.state_history = []
        self.max_history = 10
        self.temp_dir = tempfile.gettempdir()
        self.logger = logging.getLogger(__name__)
    
    def save_state(self, context, description: str = "") -> str:
        """Save current scene state and return state ID"""
        try:
            state_id = f"ai_state_{len(self.state_history)}"
            state_file = os.path.join(self.temp_dir, f"{state_id}.blend")
            
            # Save blend file
            bpy.ops.wm.save_as_mainfile(filepath=state_file, copy=True, check_existing=False)
            
            # Create state metadata
            state_info = {
                'id': state_id,
                'description': description,
                'filepath': state_file,
                'timestamp': bpy.context.scene.frame_current,
                'objects_count': len(context.scene.objects),
                'selected_objects': [obj.name for obj in context.selected_objects],
                'active_object': context.active_object.name if context.active_object else None
            }
            
            self.state_history.append(state_info)
            
            # Limit history size
            if len(self.state_history) > self.max_history:
                old_state = self.state_history.pop(0)
                self._cleanup_state_file(old_state['filepath'])
            
            return state_id
            
        except Exception as e:
            self.logger.error(f"Save state failed: {e}")
            return ""
    
    def restore_state(self, state_id: str) -> bool:
        """Restore scene to previous state"""
        try:
            # Find state in history
            state_info = None
            for state in self.state_history:
                if state['id'] == state_id:
                    state_info = state
                    break
            
            if not state_info:
                self.logger.error(f"State {state_id} not found")
                return False
            
            filepath = state_info['filepath']
            if not os.path.exists(filepath):
                self.logger.error(f"State file not found: {filepath}")
                return False
            
            # Open the saved blend file
            bpy.ops.wm.open_mainfile(filepath=filepath)
            
            self.logger.info(f"Restored state: {state_info['description']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Restore state failed: {e}")
            return False
    
    def get_state_history(self) -> List[Dict[str, Any]]:
        """Get list of saved states"""
        return [
            {
                'id': state['id'],
                'description': state['description'],
                'timestamp': state['timestamp'],
                'objects_count': state['objects_count']
            }
            for state in self.state_history
        ]
    
    def cleanup_all_states(self):
        """Clean up all saved state files"""
        for state in self.state_history:
            self._cleanup_state_file(state['filepath'])
        self.state_history.clear()
    
    def _cleanup_state_file(self, filepath: str):
        """Remove state file"""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except Exception as e:
            self.logger.warning(f"Failed to cleanup state file: {e}")


class SceneManager:
    """High-level scene management utilities"""
    
    def __init__(self, context):
        self.context = context
        self.scene = context.scene
        self.logger = logging.getLogger(__name__)
    
    def clear_scene(self, keep_camera: bool = True, keep_lights: bool = False) -> bool:
        """Clear scene objects with options to keep certain types"""
        try:
            # Select all objects
            bpy.ops.object.select_all(action='SELECT')
            
            # Deselect objects to keep
            if keep_camera:
                for obj in self.context.selected_objects:
                    if obj.type == 'CAMERA':
                        obj.select_set(False)
            
            if keep_lights:
                for obj in self.context.selected_objects:
                    if obj.type == 'LIGHT':
                        obj.select_set(False)
            
            # Delete selected objects
            bpy.ops.object.delete(use_global=False)
            
            self.logger.info("Scene cleared")
            return True
            
        except Exception as e:
            self.logger.error(f"Clear scene failed: {e}")
            return False
    
    def reset_scene_to_default(self) -> bool:
        """Reset scene to Blender default state"""
        try:
            # Clear everything
            self.clear_scene(keep_camera=False, keep_lights=False)
            
            # Add default objects
            bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
            cube = self.context.active_object
            cube.name = "Cube"
            
            bpy.ops.object.light_add(type='SUN', location=(4, 4, 8))
            light = self.context.active_object
            light.name = "Light"
            
            bpy.ops.object.camera_add(location=(7, -7, 5))
            camera = self.context.active_object
            camera.name = "Camera"
            camera.rotation_euler = (1.1, 0, 0.785)
            
            # Set camera as active
            self.scene.camera = camera
            
            # Reset timeline
            self.scene.frame_start = 1
            self.scene.frame_end = 250
            self.scene.frame_current = 1
            
            self.logger.info("Scene reset to default")
            return True
            
        except Exception as e:
            self.logger.error(f"Reset scene failed: {e}")
            return False
    
    def organize_scene_hierarchy(self) -> bool:
        """Organize objects into logical hierarchy"""
        try:
            # Create organizational empty objects
            collections = {
                'Geometry': [],
                'Lights': [],
                'Cameras': [],
                'Empties': []
            }
            
            # Categorize objects
            for obj in self.scene.objects:
                if obj.type in ['MESH', 'CURVE', 'SURFACE', 'META', 'FONT']:
                    collections['Geometry'].append(obj)
                elif obj.type == 'LIGHT':
                    collections['Lights'].append(obj)
                elif obj.type == 'CAMERA':
                    collections['Cameras'].append(obj)
                elif obj.type == 'EMPTY':
                    collections['Empties'].append(obj)
            
            # Create parent empties for each category with objects
            for category, objects in collections.items():
                if objects and len(objects) > 1:
                    # Create parent empty
                    bpy.ops.object.empty_add(location=(0, 0, 0))
                    parent_empty = self.context.active_object
                    parent_empty.name = f"{category}_Group"
                    
                    # Parent objects to the empty
                    for obj in objects:
                        obj.parent = parent_empty
                        obj.parent_type = 'OBJECT'
            
            return True
            
        except Exception as e:
            self.logger.error(f"Organize hierarchy failed: {e}")
            return False
    
    def get_scene_bounds(self) -> Tuple[Vector, Vector]:
        """Get bounding box of entire scene"""
        try:
            if not self.scene.objects:
                return Vector((0, 0, 0)), Vector((0, 0, 0))
            
            # Initialize with first object bounds
            first_obj = None
            for obj in self.scene.objects:
                if obj.type == 'MESH':
                    first_obj = obj
                    break
            
            if not first_obj:
                return Vector((0, 0, 0)), Vector((0, 0, 0))
            
            min_coord = Vector(first_obj.bound_box[0])
            max_coord = Vector(first_obj.bound_box[6])
            
            # Expand bounds for all mesh objects
            for obj in self.scene.objects:
                if obj.type == 'MESH':
                    # Transform bound box to world space
                    for corner in obj.bound_box:
                        world_corner = obj.matrix_world @ Vector(corner)
                        
                        min_coord.x = min(min_coord.x, world_corner.x)
                        min_coord.y = min(min_coord.y, world_corner.y)
                        min_coord.z = min(min_coord.z, world_corner.z)
                        
                        max_coord.x = max(max_coord.x, world_corner.x)
                        max_coord.y = max(max_coord.y, world_corner.y)
                        max_coord.z = max(max_coord.z, world_corner.z)
            
            return min_coord, max_coord
            
        except Exception as e:
            self.logger.error(f"Get scene bounds failed: {e}")
            return Vector((0, 0, 0)), Vector((0, 0, 0))
    
    def center_scene_at_origin(self) -> bool:
        """Center all scene objects at world origin"""
        try:
            min_bound, max_bound = self.get_scene_bounds()
            center = (min_bound + max_bound) / 2
            
            # Move all objects
            for obj in self.scene.objects:
                if obj.type in ['MESH', 'CURVE', 'SURFACE', 'META', 'FONT']:
                    obj.location -= center
            
            self.logger.info(f"Scene centered, moved by {-center}")
            return True
            
        except Exception as e:
            self.logger.error(f"Center scene failed: {e}")
            return False
    
    def scale_scene_to_fit(self, target_size: float = 10.0) -> bool:
        """Scale entire scene to fit within target size"""
        try:
            min_bound, max_bound = self.get_scene_bounds()
            current_size = max(max_bound - min_bound)
            
            if current_size == 0:
                return False
            
            scale_factor = target_size / current_size
            
            # Scale all objects
            for obj in self.scene.objects:
                if obj.type in ['MESH', 'CURVE', 'SURFACE', 'META', 'FONT']:
                    obj.scale *= scale_factor
                    obj.location *= scale_factor
            
            self.logger.info(f"Scene scaled by factor {scale_factor:.3f}")
            return True
            
        except Exception as e:
            self.logger.error(f"Scale scene failed: {e}")
            return False
    
    def validate_scene_integrity(self) -> Dict[str, Any]:
        """Validate scene for common issues"""
        issues = {
            'missing_materials': [],
            'missing_textures': [],
            'invalid_modifiers': [],
            'broken_constraints': [],
            'orphaned_data': [],
            'negative_scale': []
        }
        
        try:
            # Check for objects with negative scale
            for obj in self.scene.objects:
                if any(s < 0 for s in obj.scale):
                    issues['negative_scale'].append(obj.name)
            
            # Check for missing materials
            for obj in self.scene.objects:
                if hasattr(obj, 'material_slots'):
                    for slot in obj.material_slots:
                        if slot.material is None:
                            issues['missing_materials'].append(obj.name)
            
            # Check modifiers
            for obj in self.scene.objects:
                if hasattr(obj, 'modifiers'):
                    for modifier in obj.modifiers:
                        # Check for invalid modifier references
                        if hasattr(modifier, 'object') and modifier.object is None:
                            issues['invalid_modifiers'].append(f"{obj.name}.{modifier.name}")
            
            # Check for orphaned data blocks
            for data_type in [bpy.data.meshes, bpy.data.materials, bpy.data.textures]:
                for data_block in data_type:
                    if data_block.users == 0:
                        issues['orphaned_data'].append(f"{data_type.__class__.__name__}.{data_block.name}")
            
        except Exception as e:
            self.logger.error(f"Scene validation failed: {e}")
        
        return issues
    
    def cleanup_orphaned_data(self) -> int:
        """Clean up orphaned data blocks"""
        cleaned_count = 0
        
        try:
            # Purge orphaned data
            for data_type in [bpy.data.meshes, bpy.data.materials, bpy.data.textures, 
                            bpy.data.images, bpy.data.curves, bpy.data.fonts]:
                for data_block in list(data_type):
                    if data_block.users == 0:
                        data_type.remove(data_block)
                        cleaned_count += 1
            
            self.logger.info(f"Cleaned up {cleaned_count} orphaned data blocks")
            
        except Exception as e:
            self.logger.error(f"Cleanup orphaned data failed: {e}")
        
        return cleaned_count


def backup_scene_state(context) -> str:
    """Quick function to backup current scene state"""
    state_manager = SceneStateManager()
    return state_manager.save_state(context, "AI Command Backup")


def restore_scene_state(state_id: str) -> bool:
    """Quick function to restore scene state"""
    state_manager = SceneStateManager()
    return state_manager.restore_state(state_id)


def get_object_by_name(name: str) -> Optional[bpy.types.Object]:
    """Get object by name with error handling"""
    try:
        return bpy.data.objects.get(name)
    except:
        return None


def ensure_object_selected(obj) -> bool:
    """Ensure object is selected and active"""
    try:
        # Deselect all
        bpy.ops.object.select_all(action='DESELECT')
        
        # Select and activate object
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        
        return True
    except Exception as e:
        logging.getLogger(__name__).error(f"Select object failed: {e}")
        return False


def safe_object_operation(operation_func, *args, **kwargs):
    """Safely execute object operation with error handling"""
    try:
        return operation_func(*args, **kwargs)
    except Exception as e:
        logging.getLogger(__name__).error(f"Object operation failed: {e}")
        return None


def get_objects_in_radius(center: Vector, radius: float, object_types: List[str] = None) -> List[bpy.types.Object]:
    """Get objects within radius of center point"""
    objects_in_radius = []
    
    try:
        for obj in bpy.context.scene.objects:
            if object_types and obj.type not in object_types:
                continue
                
            distance = (obj.location - center).length
            if distance <= radius:
                objects_in_radius.append(obj)
    
    except Exception as e:
        logging.getLogger(__name__).error(f"Get objects in radius failed: {e}")
    
    return objects_in_radius


def batch_rename_objects(objects: List[bpy.types.Object], prefix: str = "", suffix: str = "") -> int:
    """Batch rename objects with prefix/suffix"""
    renamed_count = 0
    
    try:
        for i, obj in enumerate(objects):
            old_name = obj.name
            new_name = f"{prefix}{old_name}{suffix}"
            obj.name = new_name
            renamed_count += 1
            
    except Exception as e:
        logging.getLogger(__name__).error(f"Batch rename failed: {e}")
    
    return renamed_count


def duplicate_objects_in_pattern(objects: List[bpy.types.Object], pattern_type: str = "grid", 
                                count: int = 3, spacing: float = 2.0) -> List[bpy.types.Object]:
    """Duplicate objects in various patterns"""
    duplicated_objects = []
    
    try:
        for obj in objects:
            ensure_object_selected(obj)
            
            if pattern_type == "grid":
                for x in range(count):
                    for y in range(count):
                        if x == 0 and y == 0:  # Skip original position
                            continue
                            
                        bpy.ops.object.duplicate()
                        duplicate = bpy.context.active_object
                        duplicate.location.x += x * spacing
                        duplicate.location.y += y * spacing
                        duplicated_objects.append(duplicate)
                        
            elif pattern_type == "circle":
                import math
                angle_step = (2 * math.pi) / count
                
                for i in range(count):
                    if i == 0:
                        continue
                        
                    bpy.ops.object.duplicate()
                    duplicate = bpy.context.active_object
                    angle = i * angle_step
                    duplicate.location.x += math.cos(angle) * spacing
                    duplicate.location.y += math.sin(angle) * spacing
                    duplicated_objects.append(duplicate)
    
    except Exception as e:
        logging.getLogger(__name__).error(f"Duplicate objects failed: {e}")
    
    return duplicated_objects


# Global state manager instance
scene_state_manager = SceneStateManager()


# Module registration
def register():
    """Register scene utilities"""
    logging.basicConfig(level=logging.INFO)

def unregister():
    """Unregister scene utilities"""
    scene_state_manager.cleanup_all_states()
