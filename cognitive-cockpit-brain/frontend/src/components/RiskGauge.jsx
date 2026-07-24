import React from 'react';
import { RadialBarChart, RadialBar, ResponsiveContainer } from 'recharts';

export function RiskGauge({ riskScore = 0, riskLevel = 'LOW' }) {
  const getRiskColor = (level) => {
    switch (level) {
      case 'CRITICAL':
      case 'HIGH':
        return '#FF3B4E';
      case 'MODERATE':
        return '#FFB020';
      default:
        return '#2ED47A';
    }
  };

  const color = getRiskColor(riskLevel);

  const chartData = [
    { name: 'Risk', value: riskScore, fill: color }
  ];

  return (
    <div className="bg-[#131826] border border-[#1F2937] rounded-xl p-4 flex flex-col items-center justify-between shadow-lg">
      <div className="text-xs font-bold text-[#8A94A6] tracking-wider uppercase mb-1">
        COMPOSITE COGNITIVE RISK
      </div>
      
      <div className="relative w-full h-36 flex items-center justify-center">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            cx="50%"
            cy="50%"
            innerRadius="65%"
            outerRadius="90%"
            barSize={12}
            data={chartData}
            startAngle={180}
            endAngle={0}
          >
            <RadialBar
              minAngle={15}
              background={{ fill: '#1F2937' }}
              clockWise
              dataKey="value"
              cornerRadius={6}
            />
          </RadialBarChart>
        </ResponsiveContainer>
        
        <div className="absolute inset-0 flex flex-col items-center justify-center pt-4">
          <div className="text-3xl font-bold mono-number" style={{ color }}>
            {Math.round(riskScore)}
            <span className="text-xs text-[#8A94A6] font-normal ml-1">/ 100</span>
          </div>
          <div
            className="text-[10px] font-bold px-2 py-0.5 rounded-full uppercase mt-1 border"
            style={{
              color,
              borderColor: color,
              backgroundColor: `${color}15`
            }}
          >
            {riskLevel} RISK
          </div>
        </div>
      </div>
    </div>
  );
}
