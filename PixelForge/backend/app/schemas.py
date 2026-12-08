"""Request and response models (Pydantic v2).

PixelSettings  -> processing options shared by image, video, and presets.
OutputSettings -> adds per-file output size and filename.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.engine.image_engine import ProcessOptions, parse_hex
from backend.app.engine.palettes import PALETTES

ID_PATTERN = r"^[0-9a-f]{32}$"
PRESET_ID_PATTERN = r"^(builtin-[a-z0-9-]{1,40}|[0-9a-f]{32})$"


class PixelSettings(BaseModel):
    pixel_size: int = Field(1, ge=1, le=64)
    colors: int = Field(16, ge=2, le=64)
    palette: str = "auto"
    custom_palette: list[str] | None = Field(None, max_length=64)
    dither: Literal["none", "floyd", "bayer"] = "none"
    dither_intensity: float = Field(1.0, ge=0.0, le=1.0)
    brightness: float = Field(1.0, ge=0.0, le=2.0)
    contrast: float = Field(1.0, ge=0.0, le=2.0)
    saturation: float = Field(1.0, ge=0.0, le=2.0)
    rotate: Literal[0, 90, 180, 270] = 0
    flip_h: bool = False
    flip_v: bool = False

    @field_validator("palette")
    @classmethod
    def palette_known(cls, v: str) -> str:
        if v != "auto" and v not in PALETTES:
            raise ValueError(f"palet tidak dikenal: {v}")
        return v

    @field_validator("custom_palette")
    @classmethod
    def custom_valid(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            for color in v:
                parse_hex(color)
        return v

    def base_options(self, width: int | None, height: int | None,
                     background: str | None = None) -> ProcessOptions:
        return ProcessOptions(
            pixel_size=self.pixel_size, width=width, height=height,
            colors=self.colors, palette=self.palette, custom_palette=self.custom_palette,
            dither=self.dither, dither_intensity=self.dither_intensity,
            brightness=self.brightness, contrast=self.contrast, saturation=self.saturation,
            rotate=self.rotate, flip_h=self.flip_h, flip_v=self.flip_v, background=background,
        )


class OutputSettings(PixelSettings):
    width: int | None = Field(None, ge=1, le=4096)
    height: int | None = Field(None, ge=1, le=4096)
    filename: str | None = Field(None, max_length=120)


class ImageSettings(OutputSettings):
    background: str | None = Field(None, pattern=r"^#?[0-9a-fA-F]{6}$")
    export_format: Literal["png", "webp"] = "png"

    def to_options(self) -> ProcessOptions:
        return self.base_options(self.width, self.height, self.background)


class VideoSettings(OutputSettings):
    fps: float | None = Field(None, gt=0, le=60)
    start: float = Field(0.0, ge=0)
    end: float | None = Field(None, gt=0)
    keep_audio: bool = True

    @model_validator(mode="after")
    def trim_valid(self):
        if self.end is not None and self.end <= self.start:
            raise ValueError("end harus lebih besar dari start")
        return self

    def to_options(self) -> ProcessOptions:
        return self.base_options(self.width, self.height, None)


class PresetSettings(PixelSettings):
    """Only processing options are stored in a preset. Unknown keys are rejected."""
    model_config = ConfigDict(extra="forbid")


class ProcessRequest(BaseModel):
    image_id: str = Field(pattern=ID_PATTERN)
    settings: ImageSettings = Field(default_factory=ImageSettings)


class VideoPreviewRequest(BaseModel):
    video_id: str = Field(pattern=ID_PATTERN)
    time: float = Field(0.0, ge=0)
    settings: VideoSettings = Field(default_factory=VideoSettings)


class VideoExportRequest(BaseModel):
    video_id: str = Field(pattern=ID_PATTERN)
    settings: VideoSettings = Field(default_factory=VideoSettings)


class BatchItem(BaseModel):
    id: str = Field(pattern=ID_PATTERN)
    name: str | None = Field(None, max_length=120)


class BatchImageRequest(BaseModel):
    items: list[BatchItem] = Field(min_length=1, max_length=100)
    settings: ImageSettings = Field(default_factory=ImageSettings)


class BatchVideoRequest(BaseModel):
    items: list[BatchItem] = Field(min_length=1, max_length=100)
    settings: VideoSettings = Field(default_factory=VideoSettings)


class PresetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    settings: PresetSettings


class PresetRename(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class AppSettings(BaseModel):
    theme: Literal["dark", "light"] = "dark"
    default_preset: str | None = Field(None, pattern=PRESET_ID_PATTERN)
