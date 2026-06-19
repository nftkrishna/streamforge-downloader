from pydantic import BaseModel, HttpUrl
from typing import List, Optional

class FetchRequest(BaseModel):
    url: str

class FormatInfo(BaseModel):
    id: str
    resolution: str
    ext: str
    size: str
    type: str  # 'video' or 'audio'
    method: str  # 'instant' or 'merge'

class VideoDetails(BaseModel):
    title: str
    uploader: str
    duration: str
    thumbnail: str
    platform: str
    formats: List[FormatInfo]
