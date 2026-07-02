"use client";

import { useMemo, useEffect, useRef } from 'react';
import { useDesignSystem } from '../app/context/DesignSystemContext';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from './ui/card';
import { Cloud } from 'lucide-react';
import * as d3 from 'd3';
import cloud from 'd3-cloud';

interface WordCloudProps {
  text?: string;
}

export default function WordCloud({ text = '' }: WordCloudProps) {
  const { designMode } = useDesignSystem();
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  
  // Clean and parse text into a word frequency map
  const wordData = useMemo(() => {
    if (!text) return [];
    
    const stopWords = new Set([
      'the', 'and', 'to', 'of', 'a', 'in', 'is', 'that', 'with', 'for', 'it', 'on', 'as', 'are', 'this', 'but', 
      'by', 'from', 'we', 'they', 'our', 'be', 'at', 'have', 'or', 'an', 'not', 'you', 'your', 'about', 'how', 
      'what', 'can', 'will', 'do', 'if', 'all', 'more', 'when', 'so', 'was', 'there', 'which', 'their', 'some'
    ]);
    
    // Extract words, lowercased, only alphabetical > 2 chars
    const words = text.toLowerCase().match(/\b[a-z]{3,}\b/g) || [];
    
    const freqMap: Record<string, number> = {};
    let maxFreq = 0;
    
    words.forEach(w => {
      if (!stopWords.has(w)) {
        freqMap[w] = (freqMap[w] || 0) + 1;
        if (freqMap[w] > maxFreq) maxFreq = freqMap[w];
      }
    });

    const unsorted = Object.entries(freqMap).map(([word, count]) => ({ text: word, value: count }));
    if (unsorted.length === 0) return [];
    
    // Normalize font sizes: map counts between [15, 60] pixels for dramatic visual disparity
    const minCount = Math.min(...unsorted.map(d => d.value));
    const maxCount = maxFreq;
    const minFontSize = 15;
    const maxFontSize = 60;

    return unsorted
      .sort((a, b) => b.value - a.value)
      .slice(0, 50) // Top 50 words
      .map(item => {
        let size = minFontSize;
        if (maxCount !== minCount) {
          size = minFontSize + ((item.value - minCount) / (maxCount - minCount)) * (maxFontSize - minFontSize);
        } else {
          size = 30; // Default sizing if all words appear exactly once
        }
        return { text: item.text, size };
      });
  }, [text]);

  const isModern = designMode === 'modern';
  const colorArrayModern = ['#2563eb', '#3b82f6', '#4f46e5', '#6366f1', '#10b981', '#059669', '#8b5cf6', '#d946ef', '#0ea5e9'];
  const colorArrayDark   = ['#60a5fa', '#93c5fd', '#818cf8', '#a78bfa', '#34d399', '#6ee7b7', '#c084fc', '#e879f9', '#38bdf8'];
  const palette = isModern ? colorArrayModern : colorArrayDark;

  useEffect(() => {
    if (!containerRef.current || !svgRef.current || wordData.length === 0) return;

    // Clear previous SVG content
    d3.select(svgRef.current).selectAll('*').remove();

    const width = containerRef.current.clientWidth || 400;
    const height = containerRef.current.clientHeight || 250;

    d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height);

    const layout = cloud()
      .size([width, height])
      .words([...wordData].map(d => ({ text: d.text, size: d.size })))
      .padding(3)
      .rotate(() => (Math.random() > 0.6 ? 0 : (Math.random() > 0.5 ? 90 : -90)))
      .font('Inter, system-ui, sans-serif')
      .fontSize((d: any) => d.size)
      .on('end', draw);

    layout.start();

    function draw(words: any[]) {
      const g = d3.select(svgRef.current!)
        .append('g')
        .attr('transform', `translate(${width / 2},${height / 2})`);

      g.selectAll('text')
        .data(words)
        .enter().append('text')
        .style('font-size', d => `${d.size}px`)
        .style('font-family', 'Inter, system-ui, sans-serif')
        .style('font-weight', 'bold')
        .style('fill', (d, i) => palette[i % palette.length])
        .attr('text-anchor', 'middle')
        .attr('transform', d => `translate(${[d.x, d.y]})rotate(${d.rotate})`)
        .text(d => d.text)
        .style('opacity', 1);
    }
  }, [wordData, palette]);

  return (
    <Card className={`h-full ${isModern ? 'bg-white border-slate-200 shadow-sm' : 'glass-panel border-white/10'}`}>
      <CardHeader className="pb-2">
        <div className="flex items-center gap-2">
          <Cloud className={isModern ? 'text-blue-500' : 'text-blue-400'} size={18} />
          <CardTitle className={`text-xl font-bold ${isModern ? 'text-slate-900' : 'text-white'}`}>
            Intelligence Cloud
          </CardTitle>
        </div>
        <CardDescription className="text-xs">
          Key terms extracted from recent AI summaries
        </CardDescription>
      </CardHeader>
      <CardContent className="flex-1 w-full p-0 relative min-h-[250px]" style={{ touchAction: 'none' }}>
        {wordData.length > 0 ? (
          <div ref={containerRef} className="w-full h-full flex items-center justify-center overflow-hidden">
            <svg ref={svgRef}></svg>
          </div>
        ) : (
          <div className="w-full h-full text-sm italic text-slate-500 justify-center flex flex-col items-center">
            <Cloud className="opacity-20 mb-2" size={32} />
            Waiting for AI summary data...
          </div>
        )}
      </CardContent>
    </Card>
  );
}
