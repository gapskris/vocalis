import EnterpriseTooltip from './EnterpriseTooltip';
import { useDesignSystem } from '../app/context/DesignSystemContext';

interface MetricsGridProps {
  activeAssistants?: number;
  totalConversations?: number;
  totalQueries?: number;
  activeBots?: number;
  activeConversations7d?: number;
  totalDocuments?: number;
  deflectionRate?: number;
  estimatedSavings?: number;
  avgSentiment?: number;
  onBotsClick?: () => void;
  showTotalBots?: boolean;
  showTotalQueries?: boolean;
  showDocuments?: boolean;
  uniqueUsers?: number;
  knowledgeReliability?: number;
  conversationalDepth?: number;
  groundednessScore?: number;
  contextPrecision?: number;
  answerRelevance?: number;
  tokenRoi?: number;
  cacheHitRate?: number;
  avgTtftMs?: number;
  roiRatio?: number;
  isSuperAdmin?: boolean;
  isStealthMode?: boolean;
  humanEfficiencyScore?: number;
  topKnowledgeGaps?: Array<{ content: string; count: number }>;
}

export default function MetricsGrid({ 
  activeAssistants = 0, 
  totalConversations = 0,
  totalQueries = 0,
  activeBots = 0,
  activeConversations7d = 0,
  totalDocuments = 0,
  deflectionRate = 0,
  estimatedSavings = 0,
  avgSentiment = 0,
  onBotsClick,
  showTotalBots = true,
  showTotalQueries = true,
  showDocuments = true,
  uniqueUsers = 0,
  knowledgeReliability = 0,
  conversationalDepth = 0,
  groundednessScore = 0,
  contextPrecision = 0,
  answerRelevance = 0,
  tokenRoi = 0,
  cacheHitRate = 0,
  avgTtftMs = 0,
  roiRatio = 0,
  isSuperAdmin = false,
  isStealthMode = true,
  humanEfficiencyScore = 0,
  topKnowledgeGaps = []
}: MetricsGridProps) {
  const { theme } = useDesignSystem();
  
  const accuracyIndex = (groundednessScore === 0 && contextPrecision === 0) 
    ? Math.round(answerRelevance) 
    : Math.round((groundednessScore + contextPrecision + answerRelevance) / 3);
  
  const metrics = [
    { 
      label: 'Volume Deflection', 
      value: `${deflectionRate}%`, 
      color: '#10b981', 
      sub: 'vs Human Support',
      enterprise: 'Measures the percentage of support volume handled autonomously by AI, reducing operational overhead.',
      customer: 'Ensures customers get instant answers 24/7 without waiting for a human agent.'
    },
    { 
      label: 'Human Efficiency', 
      value: `${humanEfficiencyScore}%`, 
      color: '#3b82f6', 
      sub: 'Impact Multiplier',
      enterprise: 'A composite score measuring how much cognitive load was removed from your human team by handling complex, multi-turn queries.',
      customer: 'Shows the deep intelligence of the assistant in solving complex problems without human help.',
      sellable: true
    },
    { 
      label: 'Est. Savings', 
      value: `$${estimatedSavings.toLocaleString()}`, 
      color: '#3b82f6', 
      sub: '$5.25 per query',
      enterprise: 'Direct cost savings calculated by comparing AI query costs against equivalent human support labor rates.',
      customer: 'Allows the company to reinvest savings into product quality and lowering service costs.',
      onClick: () => document.getElementById('cost-attribution-section')?.scrollIntoView({ behavior: 'smooth', block: 'start' }),
      stealth: true // Hide financial noise to avoid pricing confusion
    },
    { 
      label: 'Intelligence Savings', 
      value: `$${tokenRoi.toFixed(3)}`, 
      color: '#06b6d4', 
      sub: 'Semantic ROI',
      enterprise: 'Total USD saved specifically by serving responses from the semantic cache (Intelligence) instead of calling expensive LLM models.',
      customer: 'A measure of the systems learning efficiency, translating into faster responses and lower costs.',
      sellable: true
    },
    { 
      label: 'Sentiment', 
      value: `${avgSentiment}/5.0`, 
      color: '#8b5cf6', 
      sub: 'Average Rating',
      enterprise: 'A leading indicator of brand loyalty and service quality across all automated touchpoints.',
      customer: 'Gives customers a voice, ensuring the AI continuously improves based on their feedback.'
    },
    { 
      label: 'Groundedness', 
      value: `${groundednessScore}%`, 
      color: '#10b981', 
      sub: 'Trust Factor',
      enterprise: 'How strictly the AI stayed within your knowledge base instructions without hallucinating.',
      customer: 'Ensures the AI is providing facts, not guesses, from the official company source.',
      sellable: true
    },
    { 
      label: 'Total Bots', 
      value: String(activeAssistants), 
      color: '#6366f1', 
      sub: 'Active Agents',
      enterprise: 'Scalable deployment of specialized agents across different departments and use cases.',
      customer: 'Access to specialized experts for every possible query, from HR to Technical Support.',
      onClick: onBotsClick
    },
    { 
      label: 'Total Queries', 
      value: String(totalQueries), 
      color: '#f59e0b', 
      sub: 'Lifetime Volume',
      enterprise: 'Demonstrates the scale and adoption of AI services within the organizational ecosystem.',
      customer: 'Proves the reliability and popularity of the assistant through massive real-world usage.'
    },
    { 
      label: 'User Reach', 
      value: String(uniqueUsers), 
      color: '#f43f5e', 
      sub: 'Unique Adoption',
      enterprise: 'Measures the unique user adoption across the enterprise, tracking platform-wide engagement.',
      customer: 'Proves the accessibility and helpfulness of AI across the entire user base.',
      powerOnly: true
    },
    { 
      label: 'Knowledge Health', 
      value: `${knowledgeReliability}%`, 
      color: '#06b6d4', 
      sub: 'Sync Integrity',
      enterprise: 'Measures the operational readiness and sync integrity of your enterprise knowledge base.',
      customer: 'Ensures the AI is always operating on the freshest, most reliable company data.',
      stealth: true
    },
    { 
      label: 'Resolution Depth', 
      value: `${conversationalDepth}`, 
      color: '#d946ef', 
      sub: 'Avg Turns/Session',
      enterprise: 'Measures conversational effectiveness by tracking the volume of complexity handled per session.',
      customer: 'Guarantees the AI can handle deep, multi-turn queries for comprehensive problem solving.',
      stealth: true
    },
    { 
      label: 'Precision', 
      value: `${contextPrecision}%`, 
      color: '#3b82f6', 
      sub: 'Context Relevance',
      enterprise: 'Measures the retrieval accuracy of your knowledge base in finding the most relevant documents.',
      customer: 'Ensures the assistant finds exactly what you need from the first try.',
      powerOnly: true
    },
    { 
      label: 'Relevance', 
      value: `${answerRelevance}%`, 
      color: '#8b5cf6', 
      sub: 'Audit Quality',
      enterprise: 'Aggregated quality score based on user feedback and automated sentiment analysis.',
      customer: 'A benchmark for how well the assistant understands and solves your specific needs.',
      powerOnly: true
    },
    { 
      label: 'Cache Hit', 
      value: `${cacheHitRate}%`, 
      color: '#f59e0b', 
      sub: 'Response Speed',
      enterprise: 'The percentage of queries handled by the pulse-window cache for sub-100ms response times.',
      customer: 'Proves the system is learning and optimizing common queries for instant answers.',
      stealth: true
    },
    { 
      label: 'Latency (ms)', 
      value: `${avgTtftMs}`, 
      color: '#ec4899', 
      sub: 'Avg TTFT',
      enterprise: 'Median Time To First Token across all active model providers and data centers.',
      customer: 'The average time you wait before the assistant starts typing its answer.',
      stealth: true
    },
    {
      label: 'Value Multiplier',
      value: `${roiRatio}x`,
      color: '#fbbf24',
      sub: 'ROI / Cost',
      enterprise: 'The efficiency ratio of business value created vs total LLM operational spend.',
      customer: 'Shows how effectively the AI is leveraging processing power to deliver high-value results.',
      stealth: true
    },
    { 
      label: 'Documents', 
      value: String(totalDocuments), 
      color: '#ec4899', 
      sub: 'Knowledge Base',
      enterprise: 'The depth of the enterprise knowledge graph powering RAG (Retrieval-Augmented Generation).',
      customer: 'Highly accurate, fact-based answers derived directly from authorized corporate data.',
      onClick: () => window.location.href = '/data-sources',
      stealth: true
    },
  ].filter(m => {
    if (isSuperAdmin) return true;
    if ((m as any).sellable) return true; 
    
    // Core metrics visible to everyone
    if (m.label === 'Total Bots' || m.label === 'Total Queries' || m.label === 'Volume Deflection' || m.label === 'Sentiment') return true;

    if (m.label === 'Total Bots' && !showTotalBots) return false;
    if (m.label === 'Total Queries' && !showTotalQueries) return false;
    if (m.label === 'Documents' && !showDocuments) return false;
    
    // Stealth/Power logic
    if (isStealthMode) {
      if ((m as any).powerOnly || (m as any).stealth) return false;
    }
    
    return true;
  });

  return (
    <div className={`grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 w-full`}>
      {metrics.map((m) => (
        <EnterpriseTooltip 
          key={m.label} 
          title={m.label} 
          enterpriseContext={m.enterprise} 
          customerContext={m.customer}
          className="w-full"
        >
          <div 
            className={`p-5 card-container flex flex-col justify-between group relative overflow-hidden h-full hover:translate-y-[-2px] transition-all duration-300 ${m.onClick ? 'cursor-pointer' : ''} ${theme === 'dark' ? 'glass-panel border-white/10 text-white neon-border' : 'bg-[#F8FAFC] text-slate-900 border-slate-200 shadow-sm'}`}
            onClick={m.onClick}
          >
            {theme === 'dark' && (
              <div className={`absolute top-0 left-0 w-1 h-3/4 top-1/2 -translate-y-1/2 rounded-r-full opacity-40`} style={{ backgroundColor: m.color }}></div>
            )}
            <p className={`text-[10px] font-black uppercase tracking-widest mb-2 ${theme === 'dark' ? 'text-slate-400 pl-3' : 'text-blue-600/70'}`}>{m.label}</p>
            <p className={`text-2xl font-black group-hover:scale-105 transition-transform origin-left ${theme === 'dark' ? 'text-white pl-3' : 'text-slate-900'}`}>{m.value}</p>
            {m.sub && <p className={`text-[9px] font-bold uppercase tracking-wider opacity-60 mt-1.5 ${theme === 'dark' ? 'text-slate-500 pl-3' : 'text-slate-500'}`}>{m.sub}</p>}
          </div>
        </EnterpriseTooltip>
      ))}
    </div>
  );
}

