import React, { useState, useEffect } from 'react';
import {
  CreditCard, ShieldCheck, FileText, Calculator, Compass, PieChart,
  Repeat, Search, CheckCircle2, AlertTriangle, FileSearch, ArrowRight,
  TrendingUp, Award, Zap, Info, Building2, Plane, Sparkles, ChevronRight,
  Upload, MessageSquare, Brain, Star, ThumbsUp, ThumbsDown, ExternalLink,
  Loader, ChevronDown, ChevronUp, Filter, X
} from 'lucide-react';

interface CardItem {
  id: string; name: string; slug: string; bank_name: string; bank_code: string;
  tier: string; current_version: {
    version_name: string; joining_fee: number; annual_fee: number;
    forex_markup_percent: number; fee_waiver_threshold: number | null;
    reward_program_name: string;
  };
}

interface AIInsights {
  pros: string[];
  cons: string[];
  best_for: string;
  not_for: string;
  verdict: string;
}

const API_BASE = '/api/v1';

export default function App() {
  const [activeTab, setActiveTab] = useState<'explorer' | 'compare' | 'calculator' | 'analyzer' | 'portfolio' | 'transfers' | 'admin' | 'card-detail'>('explorer');
  const [cards, setCards] = useState<CardItem[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedBank, setSelectedBank] = useState<string>('ALL');
  const [selectedTier, setSelectedTier] = useState<string>('ALL');
  const [selectedCardDetail, setSelectedCardDetail] = useState<any>(null);
  const [aiInsights, setAiInsights] = useState<AIInsights | null>(null);
  const [loadingAI, setLoadingAI] = useState(false);
  const [geminiAvailable, setGeminiAvailable] = useState(false);
  const [calcSpending, setCalcSpending] = useState({ TRAVEL: 40000, FOOD: 20000, SHOPPING: 25000, RENT: 30000, FUEL: 5000, GENERAL: 15000 });
  const [selectedCalcCard, setSelectedCalcCard] = useState('hdfc-infinia-metal');
  const [calcResult, setCalcResult] = useState<any>(null);
  const [uploadedPolicyText, setUploadedPolicyText] = useState('');
  const [analyzerFindings, setAnalyzerFindings] = useState<any[]>([]);
  const [qaQuestion, setQaQuestion] = useState('Do rent transactions earn reward points?');
  const [qaAnswer, setQaAnswer] = useState<any>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [compareSlugs, setCompareSlugs] = useState<string[]>(['hdfc-infinia-metal', 'sbi-cashback-card']);
  const [compareResult, setCompareResult] = useState<any>(null);
  const [portfolioSlugs, setPortfolioSlugs] = useState<string[]>(['hdfc-infinia-metal', 'sbi-cashback-card']);
  const [portfolioResult, setPortfolioResult] = useState<any>(null);
  const [transfers, setTransfers] = useState<any[]>([]);
  const [dataQuality, setDataQuality] = useState<any>(null);
  const [lounges, setLounges] = useState<any[]>([]);
  const [milestones, setMilestones] = useState<any[]>([]);
  const [showFilters, setShowFilters] = useState(false);

  useEffect(() => { fetchCards(); checkGeminiStatus(); }, []);
  useEffect(() => { if (activeTab === 'transfers') fetchTransfers(); }, [activeTab]);
  useEffect(() => { if (activeTab === 'admin') fetchDataQuality(); }, [activeTab]);
  useEffect(() => { if (activeTab === 'explorer') fetchLounges(); }, [activeTab]);

  const fetchCards = async () => {
    try {
      const res = await fetch(`${API_BASE}/cards`);
      if (res.ok) { const data = await res.json(); setCards(data.cards || []); }
    } catch (e) { console.warn("API offline", e); }
  };

  const checkGeminiStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/gemini/status`);
      if (res.ok) { const data = await res.json(); setGeminiAvailable(data.available); }
    } catch (e) { console.warn("Gemini status check failed", e); }
  };

  const handleCardClick = async (slug: string) => {
    setLoadingAI(true);
    setAiInsights(null);
    try {
      const res = await fetch(`${API_BASE}/card-detail/${slug}/full`);
      if (res.ok) { 
        const data = await res.json(); 
        setSelectedCardDetail(data);
        if (data.ai_insights) setAiInsights(data.ai_insights);
        setActiveTab('card-detail');
      }
    } catch (e) { console.error(e); }
    setLoadingAI(false);
  };

  const generateAIInsights = async () => {
    if (!selectedCardDetail) return;
    setLoadingAI(true);
    try {
      const res = await fetch(`${API_BASE}/policies/pros-cons`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(selectedCardDetail)
      });
      if (res.ok) { setAiInsights(await res.json()); }
    } catch (e) { console.error(e); }
    setLoadingAI(false);
  };

  const runCalculator = async () => {
    try {
      const res = await fetch(`${API_BASE}/rewards/calculate`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ card_slug: selectedCalcCard, monthly_spending: calcSpending })
      });
      if (res.ok) { setCalcResult(await res.json()); }
    } catch (e) { console.error(e); }
  };

  const handleAnalyzePolicy = async () => {
    if (!uploadedPolicyText.trim()) return;
    setIsAnalyzing(true);
    try {
      const blob = new Blob([uploadedPolicyText], { type: 'text/plain' });
      const formData = new FormData();
      formData.append('file', blob, 'user_policy.txt');
      const res = await fetch(`${API_BASE}/policies/upload`, { method: 'POST', body: formData });
      if (res.ok) { const data = await res.json(); setAnalyzerFindings(data.findings || []); }
    } catch (e) { console.error(e); } finally { setIsAnalyzing(false); }
  };

  const runComparison = async () => {
    if (compareSlugs.length < 2) return;
    try {
      const qs = compareSlugs.map(s => `slugs=${s}`).join('&');
      const res = await fetch(`${API_BASE}/comparison?${qs}`);
      if (res.ok) { setCompareResult(await res.json()); }
    } catch (e) { console.error(e); }
  };

  const runPortfolio = async () => {
    try {
      const res = await fetch(`${API_BASE}/portfolio/optimize`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ existing_card_slugs: portfolioSlugs, monthly_spending: calcSpending })
      });
      if (res.ok) { setPortfolioResult(await res.json()); }
    } catch (e) { console.error(e); }
  };

  const fetchTransfers = async () => {
    try {
      const res = await fetch(`${API_BASE}/transfers`);
      if (res.ok) { const data = await res.json(); setTransfers(data.transfer_partners || []); }
    } catch (e) { console.error(e); }
  };

  const fetchDataQuality = async () => {
    try {
      const res = await fetch(`${API_BASE}/admin/data-quality`);
      if (res.ok) { setDataQuality(await res.json()); }
    } catch (e) { console.error(e); }
  };

  const fetchLounges = async () => {
    try {
      const res = await fetch(`${API_BASE}/lounges/`);
      if (res.ok) { const data = await res.json(); setLounges(data.lounges || []); }
    } catch (e) { console.error(e); }
  };

  const filteredCards = cards.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(searchQuery.toLowerCase()) || c.bank_name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesBank = selectedBank === 'ALL' || c.bank_code === selectedBank;
    const matchesTier = selectedTier === 'ALL' || c.tier === selectedTier;
    return matchesSearch && matchesBank && matchesTier;
  });

  return (
    <div className="min-h-screen bg-[#0A0E17] text-slate-100 flex flex-col">
      {/* Header */}
      <header className="sticky top-0 z-50 glass-panel border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('explorer')}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-500 to-cyan-500 flex items-center justify-center">
              <CreditCard className="w-6 h-6 text-slate-950 font-bold" />
            </div>
            <div>
              <span className="text-xl font-extrabold tracking-tight text-white">Cred<span className="gradient-text">Intel</span></span>
              <span className="block text-[10px] text-emerald-400 font-semibold tracking-wider uppercase">Indian Financial Intelligence</span>
            </div>
          </div>
          <nav className="hidden md:flex items-center space-x-1">
            {[
              { id: 'explorer', label: 'Card Explorer', icon: Compass },
              { id: 'compare', label: 'Compare', icon: Repeat },
              { id: 'calculator', label: 'Calculator', icon: Calculator },
              { id: 'analyzer', label: 'AI Analyzer', icon: Brain },
              { id: 'portfolio', label: 'Portfolio', icon: PieChart },
              { id: 'transfers', label: 'Transfers', icon: Plane },
              { id: 'admin', label: 'Data Quality', icon: ShieldCheck },
            ].map(tab => {
              const Icon = tab.icon;
              return (<button key={tab.id} onClick={() => setActiveTab(tab.id as any)} className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg text-sm font-medium transition-all ${activeTab === tab.id ? 'bg-slate-800 text-emerald-400 border border-slate-700 shadow-inner' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'}`}><Icon className={`w-4 h-4 ${activeTab === tab.id ? 'text-emerald-400' : 'text-slate-400'}`} /><span>{tab.label}</span></button>);
            })}
          </nav>
          {geminiAvailable && (
            <div className="hidden lg:flex items-center space-x-2 px-3 py-1.5 rounded-full bg-purple-500/10 border border-purple-500/30 text-purple-300 text-xs font-semibold">
              <Brain className="w-4 h-4 text-purple-400" />
              <span>AI Powered</span>
            </div>
          )}
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Card Detail Page */}
        {activeTab === 'card-detail' && selectedCardDetail && (
          <div className="space-y-6">
            <button onClick={() => setActiveTab('explorer')} className="flex items-center space-x-2 text-slate-400 hover:text-white">
              <ChevronRight className="w-4 h-4 rotate-180" /><span>Back to Explorer</span>
            </button>
            
            <div className="glass-panel p-8 rounded-3xl">
              <div className="flex items-start justify-between mb-6">
                <div>
                  <span className="text-xs font-bold text-emerald-400 tracking-wider uppercase mb-1 block">{selectedCardDetail.bank} • {selectedCardDetail.tier}</span>
                  <h2 className="text-3xl font-black text-white">{selectedCardDetail.name}</h2>
                </div>
                <a href={`https://www.google.com/search?q=${encodeURIComponent(selectedCardDetail.name + ' credit card')}`} target="_blank" rel="noopener noreferrer" className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm">
                  <ExternalLink className="w-4 h-4" /><span>Official Page</span>
                </a>
              </div>

              {/* Fees Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-xs text-slate-400 block">Annual Fee</span>
                  <span className="text-xl font-bold text-white">₹{selectedCardDetail.fees.annual_fee?.toLocaleString('en-IN')}</span>
                </div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-xs text-slate-400 block">Forex Markup</span>
                  <span className="text-xl font-bold text-emerald-400">{selectedCardDetail.fees.forex_markup_percent}%</span>
                </div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-xs text-slate-400 block">Joining Fee</span>
                  <span className="text-xl font-bold text-white">₹{selectedCardDetail.fees.joining_fee?.toLocaleString('en-IN')}</span>
                </div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800">
                  <span className="text-xs text-slate-400 block">Fee Waiver</span>
                  <span className="text-xl font-bold text-cyan-400">₹{selectedCardDetail.fees.fee_waiver_threshold ? `${(selectedCardDetail.fees.fee_waiver_threshold / 100000).toFixed(1)}L` : 'N/A'}</span>
                </div>
              </div>

              {/* AI Pros/Cons */}
              <div className="mb-8">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                    <Brain className="w-5 h-5 text-purple-400" /><span>AI Analysis</span>
                  </h3>
                  {!aiInsights && geminiAvailable && (
                    <button onClick={generateAIInsights} disabled={loadingAI} className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-300 text-sm hover:bg-purple-500/20">
                      {loadingAI ? <Loader className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                      <span>{loadingAI ? 'Analyzing...' : 'Generate AI Insights'}</span>
                    </button>
                  )}
                </div>

                {aiInsights ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-5 rounded-2xl bg-emerald-500/5 border border-emerald-500/20">
                      <h4 className="font-bold text-emerald-400 mb-3 flex items-center space-x-2"><ThumbsUp className="w-4 h-4" /><span>Advantages</span></h4>
                      <ul className="space-y-2">
                        {aiInsights.pros?.map((pro: string, i: number) => (<li key={i} className="text-sm text-slate-300 flex items-start space-x-2"><CheckCircle2 className="w-4 h-4 text-emerald-400 mt-0.5 flex-shrink-0" /><span>{pro}</span></li>))}
                      </ul>
                    </div>
                    <div className="p-5 rounded-2xl bg-red-500/5 border border-red-500/20">
                      <h4 className="font-bold text-red-400 mb-3 flex items-center space-x-2"><ThumbsDown className="w-4 h-4" /><span>Disadvantages</span></h4>
                      <ul className="space-y-2">
                        {aiInsights.cons?.map((con: string, i: number) => (<li key={i} className="text-sm text-slate-300 flex items-start space-x-2"><AlertTriangle className="w-4 h-4 text-red-400 mt-0.5 flex-shrink-0" /><span>{con}</span></li>))}
                      </ul>
                    </div>
                    {aiInsights.verdict && (
                      <div className="md:col-span-2 p-4 rounded-xl bg-slate-900 border border-slate-800">
                        <span className="text-xs text-slate-400 block mb-1">AI Verdict</span>
                        <p className="text-white font-medium">{aiInsights.verdict}</p>
                        <div className="flex gap-4 mt-2 text-xs">
                          <span className="text-emerald-400">Best for: {aiInsights.best_for}</span>
                          <span className="text-red-400">Not for: {aiInsights.not_for}</span>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="p-8 rounded-2xl bg-slate-900/50 border border-slate-800 text-center">
                    <Brain className="w-12 h-12 text-slate-600 mx-auto mb-3" />
                    <p className="text-slate-400">Click "Generate AI Insights" to get personalized pros/cons analysis</p>
                  </div>
                )}
              </div>

              {/* Reward Rules */}
              {selectedCardDetail.reward_program?.rules?.length > 0 && (
                <div className="mb-8">
                  <h3 className="text-lg font-bold text-white mb-4 flex items-center space-x-2"><Award className="w-5 h-5 text-emerald-400" /><span>Reward Program</span></h3>
                  <div className="space-y-2">
                    {selectedCardDetail.reward_program.rules.map((r: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 flex items-center justify-between">
                        <div><span className="font-bold text-white block">{r.category} ({r.rule_type})</span><span className="text-xs text-slate-400">Channel: {r.channel}</span></div>
                        <div className="text-right"><span className="font-extrabold text-emerald-400 text-lg">{r.point_rate_percent}%</span>{r.cap_points && <span className="block text-xs text-slate-400">Cap: {r.cap_points}</span>}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Exclusions */}
              {selectedCardDetail.exclusions?.length > 0 && (
                <div className="mb-8">
                  <h3 className="text-lg font-bold text-white mb-4 flex items-center space-x-2"><AlertTriangle className="w-5 h-5 text-amber-400" /><span>Reward Exclusions</span></h3>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {selectedCardDetail.exclusions.map((ex: any, idx: number) => (
                      <div key={idx} className="p-3 rounded-lg bg-amber-500/5 border border-amber-500/20 text-sm">
                        <span className="font-semibold text-amber-300">{ex.category}</span>
                        {ex.mcc_code && <span className="block text-xs text-slate-400">MCC: {ex.mcc_code}</span>}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Lounges */}
              {selectedCardDetail.lounges?.length > 0 && (
                <div className="mb-8">
                  <h3 className="text-lg font-bold text-white mb-4 flex items-center space-x-2"><Plane className="w-5 h-5 text-cyan-400" /><span>Lounge Access</span></h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {selectedCardDetail.lounges.map((l: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-xl bg-cyan-500/5 border border-cyan-500/20">
                        <div className="flex items-center justify-between mb-2">
                          <span className="font-bold text-cyan-300">{l.lounge_type.replace('_', ' ')}</span>
                          <span className="text-xs bg-cyan-500/20 text-cyan-300 px-2 py-0.5 rounded">{l.free_visits_per_quarter}/quarter</span>
                        </div>
                        {l.spend_condition_amount_inr > 0 && <span className="text-xs text-slate-400">Min spend: ₹{l.spend_condition_amount_inr.toLocaleString('en-IN')}</span>}
                        {l.guest_allowed && <span className="text-xs text-emerald-400 ml-2">✓ Guest allowed</span>}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Milestones */}
              {selectedCardDetail.milestones?.length > 0 && (
                <div>
                  <h3 className="text-lg font-bold text-white mb-4 flex items-center space-x-2"><Star className="w-5 h-5 text-amber-400" /><span>Spend Milestones</span></h3>
                  <div className="space-y-2">
                    {selectedCardDetail.milestones.map((m: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 flex items-center justify-between">
                        <div>
                          <span className="font-bold text-white block">{m.title}</span>
                          <span className="text-xs text-slate-400">Spend ₹{m.spend_threshold_inr.toLocaleString('en-IN')} in {m.time_period_days} days</span>
                        </div>
                        <div className="text-right">
                          {m.voucher_value_inr > 0 && <span className="font-bold text-amber-400">₹{m.voucher_value_inr.toLocaleString('en-IN')}</span>}
                          {m.reward_points_bonus > 0 && <span className="block text-xs text-emerald-400">+{m.reward_points_bonus} pts</span>}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Explorer Tab */}
        {activeTab === 'explorer' && (
          <>
            <div className="relative mb-12 p-8 sm:p-12 rounded-3xl glass-panel border border-slate-800 overflow-hidden">
              <div className="relative z-10 max-w-3xl">
                <h1 className="text-4xl sm:text-5xl font-black tracking-tight text-white mb-4 leading-tight">Your credit cards. <br /><span className="gradient-text">Finally understood.</span></h1>
                <p className="text-slate-300 text-lg mb-8">See what your cards really cost, what the fine print hides, and how to get maximum value from every single spend with explicit data provenance.</p>
                <div className="flex flex-wrap gap-4">
                  <button onClick={() => setActiveTab('analyzer')} className="px-6 py-3.5 rounded-xl bg-gradient-to-r from-purple-500 to-purple-600 hover:from-purple-400 hover:to-purple-500 text-white font-extrabold flex items-center space-x-2 shadow-lg shadow-purple-500/25 transition-all">
                    <Brain className="w-5 h-5" /><span>Analyze Policy with AI</span>
                  </button>
                  <button onClick={() => setActiveTab('calculator')} className="px-6 py-3.5 rounded-xl bg-gradient-to-r from-emerald-500 to-emerald-600 hover:from-emerald-400 hover:to-emerald-500 text-slate-950 font-extrabold flex items-center space-x-2 shadow-lg shadow-emerald-500/25 transition-all">
                    <Calculator className="w-5 h-5" /><span>Calculate Rewards</span>
                  </button>
                </div>
              </div>
            </div>

            <div className="space-y-6">
              <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
                <div className="relative w-full sm:w-96">
                  <Search className="absolute left-3.5 top-3.5 w-4 h-4 text-slate-400" />
                  <input type="text" placeholder="Search cards by name or bank..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500" />
                </div>
                <div className="flex flex-wrap gap-2 w-full sm:w-auto">
                  <select value={selectedBank} onChange={e => setSelectedBank(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 text-sm">
                    <option value="ALL">All Banks</option>
                    <option value="HDFC">HDFC</option>
                    <option value="ICICI">ICICI</option>
                    <option value="AXIS">Axis</option>
                    <option value="SBI">SBI</option>
                    <option value="AMEX">Amex</option>
                    <option value="IDFC">IDFC</option>
                    <option value="KOTAK">Kotak</option>
                    <option value="INDUSIND">IndusInd</option>
                    <option value="RBL">RBL</option>
                    <option value="HSBC">HSBC</option>
                    <option value="SC">Standard Chartered</option>
                    <option value="AU">AU Small Finance</option>
                    <option value="BOB">Bank of Baroda</option>
                    <option value="YES">YES Bank</option>
                    <option value="FEDERAL">Federal Bank</option>
                  </select>
                  <select value={selectedTier} onChange={e => setSelectedTier(e.target.value)} className="px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 text-sm">
                    <option value="ALL">All Tiers</option>
                    <option value="ULTRA_PREMIUM">Ultra Premium</option>
                    <option value="PREMIUM">Premium</option>
                    <option value="MID_TIER">Mid Tier</option>
                    <option value="ENTRY">Entry</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredCards.slice(0, 24).map(c => (
                  <div key={c.id} onClick={() => handleCardClick(c.slug)} className="glass-panel glass-panel-hover p-6 rounded-2xl cursor-pointer">
                    <div className="flex items-center justify-between mb-4">
                      <span className="text-xs font-bold px-2.5 py-1 rounded-md bg-slate-800 text-slate-300 border border-slate-700">{c.bank_name}</span>
                      <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${c.tier === 'ULTRA_PREMIUM' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30' : c.tier === 'PREMIUM' ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30' : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'}`}>{c.tier.replace('_', ' ')}</span>
                    </div>
                    <h3 className="text-lg font-extrabold text-white mb-2">{c.name}</h3>
                    {c.current_version && (
                      <div className="space-y-2 mt-4 text-xs text-slate-300">
                        <div className="flex justify-between"><span className="text-slate-400">Annual Fee:</span><span className="font-semibold text-white">₹{c.current_version.annual_fee.toLocaleString('en-IN')}</span></div>
                        <div className="flex justify-between"><span className="text-slate-400">Forex:</span><span className="font-semibold text-emerald-400">{c.current_version.forex_markup_percent}%</span></div>
                      </div>
                    )}
                    <div className="mt-4 pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs font-semibold text-emerald-400">
                      <span className="flex items-center space-x-1"><ShieldCheck className="w-3.5 h-3.5" /><span>View Details + AI Analysis</span></span>
                      <ChevronRight className="w-4 h-4" />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {/* AI Analyzer Tab */}
        {activeTab === 'analyzer' && (
          <div className="space-y-8">
            <div className="glass-panel p-8 rounded-3xl space-y-6">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center"><Brain className="w-5 h-5 text-purple-400" /></div>
                <div>
                  <h2 className="text-2xl font-black text-white">AI Policy Analyzer</h2>
                  <p className="text-slate-400 text-xs">Upload your card's policy PDF or paste text to extract hidden charges, fees, and conditions.</p>
                </div>
              </div>

              {!geminiAvailable && (
                <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-sm">
                  <AlertTriangle className="w-4 h-4 inline mr-2" />
                  Gemini AI not configured. Add GEMINI_API_KEY to .env for AI-powered analysis.
                </div>
              )}

              <textarea rows={8} placeholder="Paste card terms, MITC, or fee schedule text here..." value={uploadedPolicyText} onChange={e => setUploadedPolicyText(e.target.value)} className="w-full p-4 rounded-2xl bg-slate-900 border border-slate-800 text-slate-200 text-sm focus:outline-none focus:border-purple-500" />

              <div className="flex gap-4">
                <button onClick={handleAnalyzePolicy} disabled={isAnalyzing} className="px-6 py-3 rounded-xl bg-gradient-to-r from-purple-500 to-purple-600 text-white font-extrabold flex items-center space-x-2">
                  {isAnalyzing ? <Loader className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
                  <span>{isAnalyzing ? 'Analyzing...' : 'Analyze with AI'}</span>
                </button>
                <label className="px-6 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold border border-slate-700 flex items-center space-x-2 cursor-pointer">
                  <Upload className="w-4 h-4" /><span>Upload PDF</span>
                  <input type="file" accept=".pdf,.txt,.docx" className="hidden" onChange={e => { const file = e.target.files?.[0]; if (file) { const reader = new FileReader(); reader.onload = (ev) => setUploadedPolicyText(ev.target?.result as string); reader.readAsText(file); } }} />
                </label>
              </div>
            </div>

            {analyzerFindings.length > 0 && (
              <div className="glass-panel p-8 rounded-3xl">
                <h3 className="text-lg font-black text-white mb-4 flex items-center space-x-2"><AlertTriangle className="w-5 h-5 text-amber-400" /><span>Detected Fine Print ({analyzerFindings.length})</span></h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {analyzerFindings.map((f, idx) => (
                    <div key={idx} className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${f.severity === 'CRITICAL' ? 'bg-red-500/10 text-red-400' : f.severity === 'IMPORTANT' ? 'bg-amber-500/10 text-amber-400' : 'bg-blue-500/10 text-blue-400'}`}>{f.severity}</span>
                        <span className="text-xs font-mono text-emerald-400">{f.amount_or_rate}</span>
                      </div>
                      <h4 className="font-extrabold text-white text-sm">{f.title}</h4>
                      <p className="text-xs text-slate-300">{f.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Calculator Tab */}
        {activeTab === 'calculator' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="glass-panel p-8 rounded-3xl space-y-6 lg:col-span-1">
              <h2 className="text-2xl font-black text-white">Spend Profile</h2>
              <select value={selectedCalcCard} onChange={e => setSelectedCalcCard(e.target.value)} className="w-full px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200">{cards.map(c => <option key={c.slug} value={c.slug}>{c.name}</option>)}</select>
              {Object.entries(calcSpending).map(([cat, amt]) => (<div key={cat}><div className="flex justify-between text-xs font-bold text-slate-300 mb-1"><span>{cat}</span><span className="text-emerald-400">₹{amt.toLocaleString('en-IN')}/mo</span></div><input type="range" min="0" max="100000" step="5000" value={amt} onChange={e => setCalcSpending({ ...calcSpending, [cat]: Number(e.target.value) })} className="w-full accent-emerald-500" /></div>))}
              <button onClick={runCalculator} className="w-full py-3.5 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950 font-extrabold">Calculate Rewards</button>
            </div>
            <div className="glass-panel p-8 rounded-3xl lg:col-span-2">
              {calcResult ? (
                <div className="space-y-6">
                  <h3 className="text-xl font-extrabold text-white">Calculation Results</h3>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Annual Spend</span><span className="text-lg font-black text-white">₹{calcResult.annual_spending_total_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Annual Reward</span><span className="text-lg font-black text-emerald-400">₹{calcResult.annual_reward_monetary_value_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Effective Fee</span><span className="text-lg font-black text-slate-200">₹{calcResult.effective_annual_fee_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Net Value</span><span className="text-xl font-black gradient-text">₹{calcResult.net_annual_value_inr?.toLocaleString('en-IN')}</span></div>
                  </div>
                  <div className="space-y-2">
                    {Object.entries(calcResult.category_breakdown || {}).map(([cat, res]: any) => (
                      <div key={cat} className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 flex items-center justify-between text-sm">
                        <span className="font-bold text-white">{cat}</span>
                        {res.status === 'EXCLUDED' ? <span className="px-2.5 py-1 rounded bg-amber-500/10 text-amber-400 font-bold text-xs">EXCLUDED</span> : <span className="font-extrabold text-emerald-400">₹{res.monetary_value_inr}/mo ({res.effective_rate_percent}%)</span>}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (<p className="text-slate-500 text-center py-16">Click Calculate to see results</p>)}
            </div>
          </div>
        )}

        {/* Portfolio Tab */}
        {activeTab === 'portfolio' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Portfolio Optimizer</h2>
            <div className="flex gap-2 flex-wrap">{cards.slice(0, 8).map(c => (<button key={c.slug} onClick={() => setPortfolioSlugs(prev => prev.includes(c.slug) ? prev.filter(s => s !== c.slug) : [...prev, c.slug])} className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${portfolioSlugs.includes(c.slug) ? 'bg-emerald-500 text-slate-950' : 'bg-slate-800 text-slate-300'}`}>{c.name}</button>))}</div>
            <button onClick={runPortfolio} className="px-6 py-2.5 rounded-xl bg-emerald-500 text-slate-950 font-bold">Optimize</button>
            {portfolioResult && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400">Annual Rewards</span><span className="text-lg font-black text-emerald-400">₹{portfolioResult.optimized_annual_rewards_inr?.toLocaleString('en-IN')}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400">Annual Fees</span><span className="text-lg font-black text-slate-200">₹{portfolioResult.total_annual_fees_inr?.toLocaleString('en-IN')}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400">Net Value</span><span className="text-xl font-black gradient-text">₹{portfolioResult.net_portfolio_annual_value_inr?.toLocaleString('en-IN')}</span></div>
              </div>
            )}
          </div>
        )}

        {/* Transfers Tab */}
        {activeTab === 'transfers' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Points Transfers</h2>
            <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-slate-800 text-slate-400"><th className="py-4 px-4">Card</th><th className="py-4 px-4">Partner</th><th className="py-4 px-4">Ratio</th><th className="py-4 px-4">Value/Point</th></tr></thead><tbody className="divide-y divide-slate-800">{transfers.map((t, i) => (<tr key={i}><td className="py-3.5 px-4 font-bold text-white">{t.card_name}</td><td className="py-3.5 px-4 text-emerald-400">{t.transfer_partner}</td><td className="py-3.5 px-4 font-mono">{t.transfer_ratio}</td><td className="py-3.5 px-4 font-bold text-emerald-400">₹{t.effective_inr_per_card_point}</td></tr>))}</tbody></table></div>
          </div>
        )}

        {/* Admin Tab */}
        {activeTab === 'admin' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Data Quality Dashboard</h2>
            <button onClick={fetchDataQuality} className="px-6 py-2.5 rounded-xl bg-emerald-500 text-slate-950 font-bold">Run Audit</button>
            {dataQuality && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Quality Score</span><span className="text-3xl font-black gradient-text">{dataQuality.quality_score_percent}%</span></div>
                <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Critical Issues</span><span className="text-3xl font-black text-red-400">{dataQuality.critical_issues_count}</span></div>
                <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Total Checks</span><span className="text-3xl font-black text-white">{dataQuality.total_checks_evaluated}</span></div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
