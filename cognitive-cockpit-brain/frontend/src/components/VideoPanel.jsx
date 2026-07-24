import React from 'react';
import { Camera } from 'lucide-react';

export function VideoPanel({ streamUrl = 'http://localhost:8000/video_feed' }) {
  return (
    <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-3 relative overflow-hidden shadow-lg h-full flex flex-col justify-center">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 text-[#00D9FF] text-xs font-bold tracking-wider uppercase">
          <Camera size={16} /> Live Cockpit Perception Stream
        </div>
        <div className="flex items-center gap-2 text-[10px] text-[#8A94A6]">
          <span className="w-2 h-2 rounded-full bg-[#2ED47A] animate-pulse"></span>
          REAL-TIME VISION
        </div>
      </div>
      
      <div className="relative rounded-lg overflow-hidden border border-[#1F2937] bg-[#0B0E14] aspect-video flex items-center justify-center">
        <img
          src={streamUrl}
          alt="Live Video Perception Stream"
          className="w-full h-full object-cover"
          onError={(e) => {
            e.target.style.display = 'none';
            e.target.nextSibling.style.display = 'flex';
          }}
        />
        <div className="hidden flex-col items-center justify-center p-6 text-center text-[#8A94A6]">
          <Camera size={32} className="mb-2 text-[#FFB020]" />
          <p className="text-xs">Connecting to camera feed...</p>
          <p className="text-[10px] opacity-60">Ensure FastAPI backend is running at http://localhost:8000</p>
        </div>
      </div>
    </div>
  );
}
