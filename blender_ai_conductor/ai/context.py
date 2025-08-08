"""
AI Context - Scene Context Management
====================================

Manages scene context information for AI processing and decision making.
"""

import bpy
import bmesh
from typing import Dict, Any, List, Optional, Set
from mathutils import Vector
import json


class SceneContext:
    """Manages Blender scene context for AI operations"""
    
    def __init__(self, context):
        self.context = context
        self.scene = context.scene
        self.emergency_stop = False
        self.stop_on_error = True
        self._cached_context = None
        self._cache_valid = False
    
    def get_full_context(self) -> Dict[str, Any]:
        """Get comprehensive scene context information"""
        if self._cache_valid and self._cached_context:
            return self._cached_context
        
        context_info = {
            'scene_info': self._get_scene_info(),
            'objects': self._get_objects_info(),
            'materials': self._get_materials_info(),
            'lighting': self._get_lighting_info(),
            'camera': self._get_camera_info(),
            'animation': self._get_animation_info(),
            'selection': self._get_selection_info(),
            'render': self._get_render_info(),
            'modifiers': self._get_modifiers_info(),
            'hierarchy': self._get_hierarchy_info()
        }
        
        self._cached_context = context_info
        self._cache_valid = True
        return context_info
    
    def get_minimal_context(self) -> Dict[str, Any]:
        """Get minimal context for quick AI queries"""
        return {
            'objects_count': len(self.scene.objects),
            'selected_count': len(self.context.selected_objects),
            'active_object': self.context.active_object.name if self.context.active_object else None,
            'mode': self.context.mode,
            'frame_current': self.scene.frame_current
        }
    
    def invalidate_cache(self):
        """Invalidate the cached context data"""
        self._cache_valid = False
        self._cached_context = None
    
    def _get_scene_info(self) -> Dict[str, Any]:
        """Get basic scene information"""
        return {
            'name': self.scene.name,
            'frame_current': self.scene.frame_current,
            'frame_start': self.scene.frame_start,
            'frame_end': self.scene.frame_end,
            'frame_step': self.scene.frame_step,
            'objects_total': len(self.scene.objects),
            'objects_visible': len([obj for obj in self.scene.objects if obj.visible_get()]),
            'mode': self.context.mode,
            'unit_system': self.scene.unit_settings.system,
            'gravity': list(self.scene.gravity) if hasattr(self.scene, 'gravity') else [0, 0, -9.81]
        }
    
    def _get_objects_info(self) -> List[Dict[str, Any]]:
        """Get information about all scene objects"""
        objects_info = []
        
        for obj in self.scene.objects:
            obj_info = {
                'name': obj.name,
                'type': obj.type,
                'location': list(obj.location),
                'rotation': list(obj.rotation_euler),
                'scale': list(obj.scale),
                'visible': obj.visible_get(),
                'select': obj.select_get(),
                'parent': obj.parent.name if obj.parent else None,
                'children_count': len(obj.children),
                'material_count': len(obj.material_slots) if hasattr(obj, 'material_slots') else 0,
                'modifier_count': len(obj.modifiers) if hasattr(obj, 'modifiers') else 0,
                'vertex_count': self._get_vertex_count(obj)
            }
            
            # Add type-specific information
            if obj.type == 'MESH':
                obj_info.update(self._get_mesh_info(obj))
            elif obj.type == 'LIGHT':
                obj_info.update(self._get_light_info(obj))
            elif obj.type == 'CAMERA':
                obj_info.update(self._get_camera_details(obj))
            
            objects_info.append(obj_info)
        
        return objects_info
    
    def _get_materials_info(self) -> List[Dict[str, Any]]:
        """Get information about all materials"""
        materials_info = []
        
        for material in bpy.data.materials:
            mat_info = {
                'name': material.name,
                'use_nodes': material.use_nodes,
                'users': material.users,
                'node_count': len(material.node_tree.nodes) if material.use_nodes else 0
            }
            
            # Get principled BSDF info if available
            if material.use_nodes:
                principled = self._find_principled_node(material)
                if principled:
                    mat_info['principled'] = {
                        'base_color': list(principled.inputs['Base Color'].default_value[:3]),
                        'metallic': principled.inputs['Metallic'].default_value,
                        'roughness': principled.inputs['Roughness'].default_value,
                        'emission_strength': principled.inputs.get('Emission Strength', {}).get('default_value', 0)
                    }
            
            materials_info.append(mat_info)
        
        return materials_info
    
    def _get_lighting_info(self) -> Dict[str, Any]:
        """Get lighting setup information"""
        lights = []
        for obj in self.scene.objects:
            if obj.type == 'LIGHT':
                light_info = {
                    'name': obj.name,
                    'light_type': obj.data.type,
                    'energy': obj.data.energy,
                    'location': list(obj.location),
                    'rotation': list(obj.rotation_euler),
                    'color': list(obj.data.color)
                }
                lights.append(light_info)
        
        # World lighting
        world_info = {
            'use_nodes': self.scene.world.use_nodes,
            'color': list(self.scene.world.color) if not self.scene.world.use_nodes else None
        }
        
        return {
            'lights': lights,
            'lights_count': len(lights),
            'world': world_info,
            'ambient_occlusion': hasattr(self.scene, 'world') and hasattr(self.scene.world, 'light_settings')
        }
    
    def _get_camera_info(self) -> Dict[str, Any]:
        """Get camera information"""
        cameras = []
        active_camera = None
        
        for obj in self.scene.objects:
            if obj.type == 'CAMERA':
                cam_info = {
                    'name': obj.name,
                    'location': list(obj.location),
                    'rotation': list(obj.rotation_euler),
                    'lens': obj.data.lens,
                    'sensor_width': obj.data.sensor_width,
                    'clip_start': obj.data.clip_start,
                    'clip_end': obj.data.clip_end
                }
                cameras.append(cam_info)
                
                if self.scene.camera == obj:
                    active_camera = cam_info
        
        return {
            'cameras': cameras,
            'cameras_count': len(cameras),
            'active_camera': active_camera
        }
    
    def _get_animation_info(self) -> Dict[str, Any]:
        """Get animation information"""
        animated_objects = []
        
        for obj in self.scene.objects:
            if obj.animation_data and obj.animation_data.action:
                anim_info = {
                    'name': obj.name,
                    'action_name': obj.animation_data.action.name,
                    'frame_range': [int(obj.animation_data.action.frame_range[0]), 
                                  int(obj.animation_data.action.frame_range[1])],
                    'fcurves_count': len(obj.animation_data.action.fcurves)
                }
                animated_objects.append(anim_info)
        
        return {
            'animated_objects': animated_objects,
            'animated_count': len(animated_objects),
            'timeline_range': [self.scene.frame_start, self.scene.frame_end],
            'current_frame': self.scene.frame_current
        }
    
    def _get_selection_info(self) -> Dict[str, Any]:
        """Get selection information"""
        selected_objects = []
        
        for obj in self.context.selected_objects:
            selected_objects.append({
                'name': obj.name,
                'type': obj.type,
                'location': list(obj.location)
            })
        
        return {
            'selected_objects': selected_objects,
            'selected_count': len(selected_objects),
            'active_object': self.context.active_object.name if self.context.active_object else None
        }
    
    def _get_render_info(self) -> Dict[str, Any]:
        """Get render settings information"""
        render = self.scene.render
        
        render_info = {
            'engine': render.engine,
            'resolution': [render.resolution_x, render.resolution_y],
            'percentage': render.resolution_percentage,
            'frame_range': [self.scene.frame_start, self.scene.frame_end],
            'fps': render.fps,
            'output_path': render.filepath
        }
        
        # Add engine-specific settings
        if render.engine == 'CYCLES':
            render_info['cycles'] = {
                'samples': self.scene.cycles.samples,
                'device': self.scene.cycles.device
            }
        elif render.engine == 'BLENDER_EEVEE':
            render_info['eevee'] = {
                'taa_render_samples': self.scene.eevee.taa_render_samples,
                'use_gtao': self.scene.eevee.use_gtao
            }
        
        return render_info
    
    def _get_modifiers_info(self) -> List[Dict[str, Any]]:
        """Get modifiers information"""
        modifiers_info = []
        
        for obj in self.scene.objects:
            if hasattr(obj, 'modifiers') and obj.modifiers:
                for modifier in obj.modifiers:
                    mod_info = {
                        'object_name': obj.name,
                        'modifier_name': modifier.name,
                        'modifier_type': modifier.type,
                        'show_viewport': modifier.show_viewport,
                        'show_render': modifier.show_render
                    }
                    
                    # Add type-specific info
                    if modifier.type == 'SUBDIVISION_SURFACE':
                        mod_info['levels'] = modifier.levels
                    elif modifier.type == 'ARRAY':
                        mod_info['count'] = modifier.count
                    elif modifier.type == 'MIRROR':
                        mod_info['use_x'] = modifier.use_axis[0]
                        mod_info['use_y'] = modifier.use_axis[1]
                        mod_info['use_z'] = modifier.use_axis[2]
                    
                    modifiers_info.append(mod_info)
        
        return modifiers_info
    
    def _get_hierarchy_info(self) -> Dict[str, Any]:
        """Get object hierarchy information"""
        root_objects = []
        parent_child_map = {}
        
        for obj in self.scene.objects:
            if obj.parent is None:
                root_objects.append(obj.name)
            else:
                parent_name = obj.parent.name
                if parent_name not in parent_child_map:
                    parent_child_map[parent_name] = []
                parent_child_map[parent_name].append(obj.name)
        
        return {
            'root_objects': root_objects,
            'parent_child_relationships': parent_child_map,
            'max_hierarchy_depth': self._calculate_max_depth()
        }
    
    def _get_vertex_count(self, obj) -> int:
        """Get vertex count for mesh objects"""
        if obj.type == 'MESH' and obj.data:
            return len(obj.data.vertices)
        return 0
    
    def _get_mesh_info(self, obj) -> Dict[str, Any]:
        """Get detailed mesh information"""
        if not obj.data:
            return {}
        
        mesh = obj.data
        return {
            'vertices': len(mesh.vertices),
            'edges': len(mesh.edges),
            'faces': len(mesh.polygons),
            'has_uv': len(mesh.uv_layers) > 0,
            'uv_layers_count': len(mesh.uv_layers),
            'vertex_groups_count': len(obj.vertex_groups)
        }
    
    def _get_light_info(self, obj) -> Dict[str, Any]:
        """Get detailed light information"""
        if not obj.data:
            return {}
        
        light = obj.data
        light_info = {
            'light_type': light.type,
            'energy': light.energy,
            'color': list(light.color)
        }
        
        # Type-specific properties
        if light.type == 'SUN':
            light_info['angle'] = light.angle
        elif light.type in ['SPOT', 'AREA']:
            light_info['size'] = light.size
        elif light.type == 'POINT':
            light_info['shadow_soft_size'] = light.shadow_soft_size
        
        return light_info
    
    def _get_camera_details(self, obj) -> Dict[str, Any]:
        """Get detailed camera information"""
        if not obj.data:
            return {}
        
        camera = obj.data
        return {
            'lens': camera.lens,
            'sensor_width': camera.sensor_width,
            'sensor_height': camera.sensor_height,
            'clip_start': camera.clip_start,
            'clip_end': camera.clip_end,
            'type': camera.type,
            'dof_enabled': camera.dof.use_dof if hasattr(camera, 'dof') else False
        }
    
    def _find_principled_node(self, material) -> Optional[Any]:
        """Find Principled BSDF node in material"""
        if not material.use_nodes:
            return None
        
        for node in material.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                return node
        
        return None
    
    def _calculate_max_depth(self) -> int:
        """Calculate maximum hierarchy depth"""
        def get_depth(obj, current_depth=0):
            if not obj.children:
                return current_depth
            return max(get_depth(child, current_depth + 1) for child in obj.children)
        
        root_objects = [obj for obj in self.scene.objects if obj.parent is None]
        if not root_objects:
            return 0
        
        return max(get_depth(obj) for obj in root_objects)
    
    def get_objects_by_type(self, object_type: str) -> List[str]:
        """Get objects of specific type"""
        return [obj.name for obj in self.scene.objects if obj.type == object_type]
    
    def get_selected_objects_info(self) -> List[Dict[str, Any]]:
        """Get detailed information about selected objects"""
        selected_info = []
        
        for obj in self.context.selected_objects:
            obj_info = {
                'name': obj.name,
                'type': obj.type,
                'location': list(obj.location),
                'rotation': list(obj.rotation_euler),
                'scale': list(obj.scale),
                'dimensions': list(obj.dimensions)
            }
            
            if obj.type == 'MESH' and obj.data:
                obj_info['vertices'] = len(obj.data.vertices)
                obj_info['faces'] = len(obj.data.polygons)
            
            selected_info.append(obj_info)
        
        return selected_info
    
    def get_context_summary(self) -> str:
        """Get human-readable context summary"""
        info = self.get_minimal_context()
        
        summary = f"""Current Blender Scene:
• {info['objects_count']} objects in scene
• {info['selected_count']} objects selected
• Active object: {info['active_object'] or 'None'}
• Current mode: {info['mode']}
• Frame: {info['frame_current']}
"""
        
        # Add object type breakdown
        type_counts = {}
        for obj in self.scene.objects:
            obj_type = obj.type
            type_counts[obj_type] = type_counts.get(obj_type, 0) + 1
        
        if type_counts:
            summary += "\nObject types:\n"
            for obj_type, count in sorted(type_counts.items()):
                summary += f"• {obj_type}: {count}\n"
        
        return summary
    
    def export_context_json(self, filepath: str):
        """Export full context to JSON file"""
        context_data = self.get_full_context()
        try:
            with open(filepath, 'w') as f:
                json.dump(context_data, f, indent=2, default=str)
            return True
        except Exception as e:
            print(f"Context export failed: {e}")
            return False
    
    def is_scene_empty(self) -> bool:
        """Check if scene is essentially empty"""
        # Count non-default objects (excluding default cube, light, camera)
        non_default = 0
        for obj in self.scene.objects:
            if not (obj.name.startswith('Cube') or 
                   obj.name.startswith('Light') or 
                   obj.name.startswith('Camera')):
                non_default += 1
        
        return non_default == 0 and len(self.scene.objects) <= 3
    
    def get_scene_complexity_score(self) -> int:
        """Calculate scene complexity score (0-100)"""
        score = 0
        
        # Objects (30 points max)
        obj_count = len(self.scene.objects)
        score += min(30, obj_count * 2)
        
        # Materials (20 points max) 
        mat_count = len(bpy.data.materials)
        score += min(20, mat_count * 3)
        
        # Lights (15 points max)
        light_count = len([obj for obj in self.scene.objects if obj.type == 'LIGHT'])
        score += min(15, light_count * 5)
        
        # Animation (20 points max)
        animated_count = len([obj for obj in self.scene.objects 
                            if obj.animation_data and obj.animation_data.action])
        score += min(20, animated_count * 10)
        
        # Modifiers (15 points max)
        modifier_count = sum(len(obj.modifiers) for obj in self.scene.objects 
                           if hasattr(obj, 'modifiers'))
        score += min(15, modifier_count * 3)
        
        return min(100, score)


class ContextChangeDetector:
    """Detects changes in scene context to invalidate cache"""
    
    def __init__(self, scene_context: SceneContext):
        self.scene_context = scene_context
        self.last_object_count = 0
        self.last_selection_hash = ""
        self.last_frame = 0
        
    def check_for_changes(self) -> bool:
        """Check if scene context has changed"""
        scene = self.scene_context.scene
        context = self.scene_context.context
        
        # Check object count
        current_object_count = len(scene.objects)
        if current_object_count != self.last_object_count:
            self.last_object_count = current_object_count
            self.scene_context.invalidate_cache()
            return True
        
        # Check selection
        current_selection = [obj.name for obj in context.selected_objects]
        selection_hash = str(hash(tuple(sorted(current_selection))))
        if selection_hash != self.last_selection_hash:
            self.last_selection_hash = selection_hash
            self.scene_context.invalidate_cache()
            return True
        
        # Check frame
        if scene.frame_current != self.last_frame:
            self.last_frame = scene.frame_current
            self.scene_context.invalidate_cache()
            return True
        
        return False


# Module registration functions
def register():
    """Register context management components"""
    pass

def unregister():
    """Unregister context management components"""
    pass
