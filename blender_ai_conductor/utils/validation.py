"""
Validation Utils - Input Validation and Safety Checks
====================================================

Validation utilities for AI commands, user input, and safety checks.
"""

import bpy
import json
import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of a validation check"""
    is_valid: bool
    error: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class CommandValidator:
    """Validates AI-generated commands for safety and correctness"""
    
    # Dangerous operations that require extra caution
    DANGEROUS_OPERATIONS = [
        'delete_all_objects',
        'clear_scene',
        'reset_scene',
        'delete_object',
        'remove_material',
        'delete_collection'
    ]
    
    # Required fields for different command types
    REQUIRED_FIELDS = {
        'create_object': ['type'],
        'modify_object': [],  # name can be optional if active object exists
        'delete_object': ['name'],
        'create_material': ['name'],
        'apply_material': ['material'],
        'setup_lighting': ['type'],
        'create_animation': ['type'],
        'batch_operations': ['operations'],
        'scene_template': ['template'],
        'camera_setup': [],
        'render_settings': []
    }
    
    # Valid values for specific parameters
    VALID_VALUES = {
        'object_type': ['MESH', 'CUBE', 'SPHERE', 'CYLINDER', 'PLANE', 'CONE', 
                       'TORUS', 'LIGHT', 'CAMERA', 'EMPTY', 'CURVE'],
        'light_type': ['SUN', 'POINT', 'SPOT', 'AREA'],
        'lighting_type': ['basic', 'three_point', 'studio', 'hdri', 'natural'],
        'animation_type': ['location', 'rotation', 'scale', 'custom'],
        'render_engine': ['BLENDER_EEVEE', 'CYCLES', 'BLENDER_WORKBENCH']
    }
    
    def __init__(self):
        self.safety_mode = True
        self.max_batch_size = 50
        self.max_recursion_depth = 5
    
    def validate_command_structure(self, command: Dict[str, Any]) -> ValidationResult:
        """Validate basic command structure"""
        try:
            # Check required top-level fields
            if not isinstance(command, dict):
                return ValidationResult(False, "Command must be a dictionary")
            
            if 'action' not in command:
                return ValidationResult(False, "Command missing 'action' field")
            
            action = command['action']
            if not isinstance(action, str):
                return ValidationResult(False, "Action must be a string")
            
            # Check if action is supported
            if action not in self.REQUIRED_FIELDS:
                return ValidationResult(False, f"Unsupported action: {action}")
            
            # Check required fields for this action
            parameters = command.get('parameters', {})
            required_fields = self.REQUIRED_FIELDS[action]
            
            for field in required_fields:
                if field not in parameters:
                    return ValidationResult(False, f"Missing required parameter: {field}")
            
            return ValidationResult(True)
            
        except Exception as e:
            return ValidationResult(False, f"Structure validation error: {str(e)}")
    
    def validate_command_safety(self, command: Dict[str, Any]) -> ValidationResult:
        """Validate command for safety concerns"""
        try:
            action = command.get('action', '')
            parameters = command.get('parameters', {})
            warnings = []
            
            # Check for dangerous operations
            if action in self.DANGEROUS_OPERATIONS:
                if self.safety_mode:
                    return ValidationResult(
                        False, 
                        f"Dangerous operation '{action}' blocked in safety mode"
                    )
                else:
                    warnings.append(f"Dangerous operation: {action}")
            
            # Check batch size limits
            if action == 'batch_operations':
                operations = parameters.get('operations', [])
                if len(operations) > self.max_batch_size:
                    return ValidationResult(
                        False, 
                        f"Batch size {len(operations)} exceeds maximum {self.max_batch_size}"
                    )
            
            # Check for recursive operations
            if self._check_recursion(command, depth=0):
                return ValidationResult(False, "Recursive operations detected")
            
            # Validate numeric ranges
            range_check = self._validate_numeric_ranges(parameters)
            if not range_check.is_valid:
                return range_check
            
            return ValidationResult(True, warnings=warnings)
            
        except Exception as e:
            return ValidationResult(False, f"Safety validation error: {str(e)}")
    
    def validate_command_parameters(self, command: Dict[str, Any]) -> ValidationResult:
        """Validate command parameters"""
        try:
            action = command.get('action', '')
            parameters = command.get('parameters', {})
            warnings = []
            
            # Action-specific validation
            if action == 'create_object':
                result = self._validate_create_object_params(parameters)
                if not result.is_valid:
                    return result
                warnings.extend(result.warnings)
            
            elif action == 'modify_object':
                result = self._validate_modify_object_params(parameters)
                if not result.is_valid:
                    return result
                warnings.extend(result.warnings)
            
            elif action == 'create_material':
                result = self._validate_material_params(parameters)
                if not result.is_valid:
                    return result
                warnings.extend(result.warnings)
            
            elif action == 'setup_lighting':
                result = self._validate_lighting_params(parameters)
                if not result.is_valid:
                    return result
                warnings.extend(result.warnings)
            
            elif action == 'create_animation':
                result = self._validate_animation_params(parameters)
                if not result.is_valid:
                    return result
                warnings.extend(result.warnings)
            
            return ValidationResult(True, warnings=warnings)
            
        except Exception as e:
            return ValidationResult(False, f"Parameter validation error: {str(e)}")
    
    def validate_command(self, command: Dict[str, Any]) -> ValidationResult:
        """Comprehensive command validation"""
        try:
            # Structure validation
            structure_result = self.validate_command_structure(command)
            if not structure_result.is_valid:
                return structure_result
            
            # Safety validation
            safety_result = self.validate_command_safety(command)
            if not safety_result.is_valid:
                return safety_result
            
            # Parameter validation
            param_result = self.validate_command_parameters(command)
            if not param_result.is_valid:
                return param_result
            
            # Combine warnings
            all_warnings = []
            all_warnings.extend(structure_result.warnings)
            all_warnings.extend(safety_result.warnings)
            all_warnings.extend(param_result.warnings)
            
            return ValidationResult(True, warnings=all_warnings)
            
        except Exception as e:
            return ValidationResult(False, f"Validation error: {str(e)}")
    
    def _validate_create_object_params(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate create_object parameters"""
        warnings = []
        
        # Check object type
        obj_type = params.get('type', '').upper()
        if obj_type and obj_type not in self.VALID_VALUES['object_type']:
            return ValidationResult(False, f"Invalid object type: {obj_type}")
        
        # Check location
        location = params.get('location')
        if location:
            if not self._validate_vector3(location):
                return ValidationResult(False, "Invalid location vector")
            if any(abs(coord) > 1000 for coord in location):
                warnings.append("Location coordinates are very large")
        
        # Check scale
        scale = params.get('scale')
        if scale:
            if not self._validate_vector3(scale):
                return ValidationResult(False, "Invalid scale vector")
            if any(s <= 0 for s in scale):
                return ValidationResult(False, "Scale values must be positive")
            if any(s > 100 for s in scale):
                warnings.append("Scale values are very large")
        
        # Light-specific checks
        if obj_type == 'LIGHT':
            light_type = params.get('light_type', 'POINT')
            if light_type not in self.VALID_VALUES['light_type']:
                return ValidationResult(False, f"Invalid light type: {light_type}")
            
            energy = params.get('energy', 1.0)
            if not isinstance(energy, (int, float)):
                return ValidationResult(False, "Light energy must be a number")
            if energy < 0:
                return ValidationResult(False, "Light energy cannot be negative")
            if energy > 10000:
                warnings.append("Light energy is very high")
        
        return ValidationResult(True, warnings=warnings)
    
    def _validate_modify_object_params(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate modify_object parameters"""
        warnings = []
        
        # Check if object exists (if name provided)
        obj_name = params.get('name')
        if obj_name and not bpy.data.objects.get(obj_name):
            return ValidationResult(False, f"Object '{obj_name}' not found")
        
        # Validate transformation vectors
        for param in ['location', 'rotation', 'scale']:
            value = params.get(param)
            if value and not self._validate_vector3(value):
                return ValidationResult(False, f"Invalid {param} vector")
        
        # Check scale values
        scale = params.get('scale')
        if scale:
            if any(s <= 0 for s in scale):
                return ValidationResult(False, "Scale values must be positive")
            if any(s > 100 for s in scale):
                warnings.append("Scale values are very large")
        
        return ValidationResult(True, warnings=warnings)
    
    def _validate_material_params(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate material parameters"""
        warnings = []
        
        # Check material name
        name = params.get('name', '')
        if not name or not isinstance(name, str):
            return ValidationResult(False, "Material name is required")
        
        # Check color values
        base_color = params.get('base_color')
        if base_color:
            if not self._validate_color(base_color):
                return ValidationResult(False, "Invalid base color (must be RGB values 0-1)")
        
        # Check metallic and roughness values
        for param in ['metallic', 'roughness']:
            value = params.get(param)
            if value is not None:
                if not isinstance(value, (int, float)):
                    return ValidationResult(False, f"{param} must be a number")
                if not (0 <= value <= 1):
                    return ValidationResult(False, f"{param} must be between 0 and 1")
        
        return ValidationResult(True, warnings=warnings)
    
    def _validate_lighting_params(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate lighting parameters"""
        warnings = []
        
        # Check lighting type
        lighting_type = params.get('type', '').lower()
        if lighting_type not in self.VALID_VALUES['lighting_type']:
            return ValidationResult(False, f"Invalid lighting type: {lighting_type}")
        
        # Check energy values
        for energy_param in ['key_energy', 'fill_energy', 'back_energy']:
            energy = params.get(energy_param)
            if energy is not None:
                if not isinstance(energy, (int, float)):
                    return ValidationResult(False, f"{energy_param} must be a number")
                if energy < 0:
                    return ValidationResult(False, f"{energy_param} cannot be negative")
                if energy > 10000:
                    warnings.append(f"{energy_param} is very high")
        
        return ValidationResult(True, warnings=warnings)
    
    def _validate_animation_params(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate animation parameters"""
        warnings = []
        
        # Check animation type
        anim_type = params.get('type', '').lower()
        if anim_type not in self.VALID_VALUES['animation_type']:
            return ValidationResult(False, f"Invalid animation type: {anim_type}")
        
        # Check frame values
        start_frame = params.get('start_frame', 1)
        end_frame = params.get('end_frame', 50)
        
        if not isinstance(start_frame, int) or not isinstance(end_frame, int):
            return ValidationResult(False, "Frame values must be integers")
        
        if start_frame >= end_frame:
            return ValidationResult(False, "End frame must be after start frame")
        
        if end_frame - start_frame > 10000:
            warnings.append("Animation duration is very long")
        
        return ValidationResult(True, warnings=warnings)
    
    def _validate_vector3(self, vector) -> bool:
        """Validate 3D vector"""
        try:
            return (isinstance(vector, (list, tuple)) and 
                   len(vector) == 3 and 
                   all(isinstance(v, (int, float)) for v in vector))
        except:
            return False
    
    def _validate_color(self, color) -> bool:
        """Validate color values (RGB 0-1)"""
        try:
            return (isinstance(color, (list, tuple)) and 
                   len(color) == 3 and 
                   all(isinstance(c, (int, float)) and 0 <= c <= 1 for c in color))
        except:
            return False
    
    def _validate_numeric_ranges(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate numeric parameter ranges"""
        warnings = []
        
        # Check for extremely large values
        for key, value in params.items():
            if isinstance(value, (int, float)):
                if abs(value) > 1e6:
                    warnings.append(f"Parameter '{key}' has extremely large value: {value}")
                elif abs(value) < 1e-10 and value != 0:
                    warnings.append(f"Parameter '{key}' has extremely small value: {value}")
        
        return ValidationResult(True, warnings=warnings)
    
    def _check_recursion(self, command: Dict[str, Any], depth: int = 0) -> bool:
        """Check for recursive command structures"""
        if depth > self.max_recursion_depth:
            return True
        
        if command.get('action') == 'batch_operations':
            operations = command.get('parameters', {}).get('operations', [])
            for op in operations:
                if self._check_recursion(op, depth + 1):
                    return True
        
        return False
    
    def set_safety_mode(self, enabled: bool):
        """Enable/disable safety mode"""
        self.safety_mode = enabled
    
    def add_dangerous_operation(self, operation: str):
        """Add operation to dangerous operations list"""
        if operation not in self.DANGEROUS_OPERATIONS:
            self.DANGEROUS_OPERATIONS.append(operation)
    
    def remove_dangerous_operation(self, operation: str):
        """Remove operation from dangerous operations list"""
        if operation in self.DANGEROUS_OPERATIONS:
            self.DANGEROUS_OPERATIONS.remove(operation)


class InputValidator:
    """Validates user input in UI elements"""
    
    @staticmethod
    def validate_api_key(api_key: str, provider: str = "") -> ValidationResult:
        """Validate API key format"""
        if not api_key or not api_key.strip():
            return ValidationResult(False, "API key cannot be empty")
        
        api_key = api_key.strip()
        
        if len(api_key) < 10:
            return ValidationResult(False, "API key appears to be too short")
        
        if len(api_key) > 200:
            return ValidationResult(False, "API key appears to be too long")
        
        # Provider-specific validation
        if provider.lower() == 'openai':
            if not api_key.startswith('sk-'):
                return ValidationResult(False, "OpenAI API keys should start with 'sk-'")
        elif provider.lower() == 'anthropic':
            if not api_key.startswith('sk-ant-'):
                return ValidationResult(False, "Anthropic API keys should start with 'sk-ant-'")
        
        return ValidationResult(True)
    
    @staticmethod
    def validate_endpoint_url(url: str) -> ValidationResult:
        """Validate endpoint URL"""
        if not url or not url.strip():
            return ValidationResult(False, "URL cannot be empty")
        
        url = url.strip()
        
        # Basic URL format check
        url_pattern = re.compile(
            r'^https?://'  # http or https
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
            r'localhost|'  # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
            r'(?::\d+)?'  # port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        
        if not url_pattern.match(url):
            return ValidationResult(False, "Invalid URL format")
        
        return ValidationResult(True)
    
    @staticmethod
    def validate_port_number(port: str) -> ValidationResult:
        """Validate port number"""
        try:
            port_num = int(port)
            if not (1024 <= port_num <= 65535):
                return ValidationResult(False, "Port must be between 1024 and 65535")
            return ValidationResult(True)
        except ValueError:
            return ValidationResult(False, "Port must be a valid number")
    
    @staticmethod
    def validate_model_name(model_name: str, provider: str = "") -> ValidationResult:
        """Validate model name"""
        if not model_name or not model_name.strip():
            return ValidationResult(False, "Model name cannot be empty")
        
        model_name = model_name.strip()
        
        # Basic validation
        if len(model_name) < 2:
            return ValidationResult(False, "Model name too short")
        
        if len(model_name) > 100:
            return ValidationResult(False, "Model name too long")
        
        # Check for valid characters (alphanumeric, hyphens, dots, underscores)
        if not re.match(r'^[a-zA-Z0-9\-\._]+$', model_name):
            return ValidationResult(False, "Model name contains invalid characters")
        
        return ValidationResult(True)


def validate_command(command: Dict[str, Any]) -> ValidationResult:
    """Convenience function to validate a command"""
    validator = CommandValidator()
    return validator.validate_command(command)


def validate_api_key(api_key: str, provider: str = "") -> ValidationResult:
    """Convenience function to validate API key"""
    return InputValidator.validate_api_key(api_key, provider)


def validate_endpoint_url(url: str) -> ValidationResult:
    """Convenience function to validate endpoint URL"""
    return InputValidator.validate_endpoint_url(url)


# Module registration functions
def register():
    """Register validation components"""
    pass

def unregister():
    """Unregister validation components"""
    pass
