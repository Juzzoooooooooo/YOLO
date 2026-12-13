"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Traffic Control System Simulation"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "sqlite:///./traffic_control.db"
    
    # YOLO Configuration
    YOLO_WEIGHTS_PATH: str = "yolov4-tiny.weights"
    YOLO_CONFIG_PATH: str = "yolov4-tiny.cfg"
    YOLO_CLASSES_PATH: str = "coco.names"
    YOLO_CONFIDENCE_THRESHOLD: float = 0.5
    YOLO_NMS_THRESHOLD: float = 0.4
    # CPU-optimized defaults: small input + long interval = low CPU load.
    YOLO_INPUT_SIZE: int = 160        # was 256 — 2.56× fewer multiply-adds
    YOLO_CPU_THREADS: int = 2
    YOLO_INFERENCE_INTERVAL: float = 2.0   # was 1.0 — infer every 2 s max
    YOLO_USE_OPENCL: bool = False
    
    # Simulation
    DEFAULT_SIMULATION_SPEED: float = 1.0
    MAX_SIMULATION_SPEED: float = 10.0
    DEMO_MODE: bool = True
    
    # Traffic Density Thresholds
    DENSITY_LOW_MAX: int = 5
    DENSITY_MODERATE_MAX: int = 10
    DENSITY_HIGH_MAX: int = 20
    
    # Signal Timing (seconds)
    SIGNAL_GREEN_LOW: int = 20
    SIGNAL_GREEN_MODERATE: int = 30
    SIGNAL_GREEN_HIGH: int = 45
    SIGNAL_GREEN_VERY_HIGH: int = 60
    SIGNAL_YELLOW: int = 3
    SIGNAL_ALL_RED: int = 2
    SIGNAL_MIN_GREEN: int = 15
    SIGNAL_MAX_GREEN: int = 90
    
    # Hardware (Raspberry Pi)
    HARDWARE_ENABLED: bool = False
    HARDWARE_HOST: str = "192.168.1.100"
    HARDWARE_PORT: int = 5000
    ADAPTIVE_CONTROLLER_AUTOSTART: bool = True
    ADAPTIVE_SECONDS_PER_VEHICLE: float = 2.0
    CHANNEL_COUNT: int = 8  # 8 sensors and 8 traffic lights

    # MCP23017 physical output (disabled until driver circuitry is verified)
    MCP_OUTPUT_ENABLED: bool = False
    MCP_I2C_BUS: int = 1
    MCP_FIRST_ADDRESS: int = 0x20
    MCP_SECOND_ADDRESS: int = 0x21
    MCP_ACTIVE_HIGH: bool = True

    # Pico USB serial telemetry
    PICO_SERIAL_ENABLED: bool = False
    PICO_SERIAL_PORT: str = "/dev/ttyACM0"
    PICO_BAUD_RATE: int = 115200
    ULTRASONIC_PRESENCE_THRESHOLD_CM: float = 35.0
    ULTRASONIC_STALE_SECONDS: float = 3.0

    # Multi-camera monitoring
    CAMERA_MAX_ACTIVE: int = 8
    CAMERA_PROCESS_FPS: float = 3.0        # was 5.0 — 40% fewer frames decoded
    CAMERA_CAPTURE_WIDTH: int = 320        # was 640 — 4× fewer pixels captured
    CAMERA_CAPTURE_HEIGHT: int = 240       # was 300
    CAMERA_CAPTURE_FPS: int = 3            # was 5
    CAMERA_FORCE_MJPEG: bool = True
    CAMERA_STALE_SECONDS: float = 5.0
    CAMERA_JPEG_QUALITY: int = 55          # was 75 — lower = less encode time
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    def get_cors_origins(self) -> List[str]:
        """Parse CORS origins from comma-separated string"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    def get_density_level(self, vehicle_count: int) -> str:
        """Determine traffic density level based on vehicle count"""
        if vehicle_count <= self.DENSITY_LOW_MAX:
            return "LOW"
        elif vehicle_count <= self.DENSITY_MODERATE_MAX:
            return "MODERATE"
        elif vehicle_count <= self.DENSITY_HIGH_MAX:
            return "HIGH"
        else:
            return "VERY_HIGH"
    
    def get_green_duration(self, density_level: str) -> int:
        """Get green signal duration based on density level"""
        durations = {
            "LOW": self.SIGNAL_GREEN_LOW,
            "MODERATE": self.SIGNAL_GREEN_MODERATE,
            "HIGH": self.SIGNAL_GREEN_HIGH,
            "VERY_HIGH": self.SIGNAL_GREEN_VERY_HIGH
        }
        return durations.get(density_level, self.SIGNAL_GREEN_MODERATE)


# Global settings instance
settings = Settings()
