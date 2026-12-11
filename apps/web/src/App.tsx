/// <reference types="vite/client" />
import React, { useState, useEffect } from 'react';
import {
  CreditCard, ShieldCheck, FileText, Calculator, Compass, PieChart,
  Repeat, Search, CheckCircle2, AlertTriangle, FileSearch, ArrowRight,
  TrendingUp, Award, Zap, Info, Building2, Plane, Sparkles, ChevronRight,
  Upload, MessageSquare, Brain, Star, ThumbsUp, ThumbsDown, ExternalLink,
  Loader, ChevronDown, ChevronUp, Filter, X, Wallet, Tag, Clock, Plus, Trash2
} from 'lucide-react';

interface CardItem {
  id: string; name: string; slug: string; bank_name: string; bank_code: string;
  tier: string; current_version: {
    version_name: string; joining_fee: number; annual_fee: number;
    forex_markup_percent: number | null; fee_waiver_threshold: number | null;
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

const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

export default function App() {
  const [activeTab, setActiveTab] = useState<'explorer' | 'wallet' | 'compare' | 'calculator' | 'analyzer' | 'offers' | 'transfers' | 'admin' | 'card-detail' | 'portfolio' | 'lounges' | 'recommendations' | 'account'>('explorer');
  const [cards, setCards] = useState<CardItem[]>([]);
  const [visibleCards, setVisibleCards] = useState(24);
  const [pickerSearch, setPickerSearch] = useState('');
  const [income, setIncome] = useState(100000);
  const [feeBudget, setFeeBudget] = useState(5000);
  const [recommendations, setRecommendations] = useState<any[] | null>(null);
  const [transferPoints, setTransferPoints] = useState(10000);
  const [conversion, setConversion] = useState<any[] | null>(null);
  const [loungeCity, setLoungeCity] = useState('');
  const [loungeCard, setLoungeCard] = useState('');
  const [loungeResults, setLoungeResults] = useState<any[] | null>(null);
  const [featureError, setFeatureError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedBank, setSelectedBank] = useState<string>('ALL');
  const [selectedTier, setSelectedTier] = useState<string>('ALL');
  const [selectedCardDetail, setSelectedCardDetail] = useState<any>(null);
  const [aiInsights, setAiInsights] = useState<AIInsights | null>(null);
  const [loadingAI, setLoadingAI] = useState(false);
  const [geminiAvailable, setGeminiAvailable] = useState(false);
  
  // Wallet state
  const [account, setAccount] = useState<any>(null);
  const [authReady, setAuthReady] = useState(false);
  const [registerMode, setRegisterMode] = useState(false);
  const [authEmail, setAuthEmail] = useState('');
  const [authPassword, setAuthPassword] = useState('');
  const [authName, setAuthName] = useState('');
  const [authBusy, setAuthBusy] = useState(false);
  const readGuestWallet = (): string[] => { try { const v = JSON.parse(localStorage.getItem('credintel-wallet') || '[]'); return Array.isArray(v) ? v.filter((s: unknown) => typeof s === 'string') : []; } catch { return []; } };
  const [walletCards, setWalletCards] = useState<string[]>(() => { try { const v = JSON.parse(localStorage.getItem('credintel-wallet') || '[]'); return Array.isArray(v) ? v.filter((s: unknown) => typeof s === 'string') : []; } catch { return []; } });
  useEffect(() => { if (authReady && !account) { try { localStorage.setItem('credintel-wallet', JSON.stringify(walletCards)); } catch { /* storage unavailable */ } } }, [walletCards, account, authReady]);
  const [walletSearch, setWalletSearch] = useState('');
  const [showCardPicker, setShowCardPicker] = useState(false);
  
  // Calculator state
  const [calcSpending, setCalcSpending] = useState({ TRAVEL: 40000, FOOD: 20000, SHOPPING: 25000, RENT: 30000, FUEL: 5000, GENERAL: 15000 });
  const [selectedCalcCard, setSelectedCalcCard] = useState('hdfc-infinia-metal');
  const [calcResult, setCalcResult] = useState<any>(null);
  
  // AI Analyzer state
  const [uploadedPolicyText, setUploadedPolicyText] = useState('');
  const [analyzerFindings, setAnalyzerFindings] = useState<any[]>([]);
  const [qaQuestion, setQaQuestion] = useState('Do rent transactions earn reward points?');
  const [qaAnswer, setQaAnswer] = useState<any>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [geminiAnalysis, setGeminiAnalysis] = useState<any>(null);
  const [cloudAI, setCloudAI] = useState(false);
  const [policyDocumentId, setPolicyDocumentId] = useState<string | null>(null);
  const [policyQuestion, setPolicyQuestion] = useState('What are the reward exclusions and caps?');
  const [policyAnswer, setPolicyAnswer] = useState<any>(null);
  const [askingPolicy, setAskingPolicy] = useState(false);
  
  // Compare state
  const [compareSlugs, setCompareSlugs] = useState<string[]>(['hdfc-infinia-metal', 'sbi-cashback-card']);
  const [compareResult, setCompareResult] = useState<any>(null);
  
  // Portfolio state
  const [portfolioSlugs, setPortfolioSlugs] = useState<string[]>(['hdfc-infinia-metal', 'sbi-cashback-card']);
  const [portfolioResult, setPortfolioResult] = useState<any>(null);
  
  // Transfers state
  const [transfers, setTransfers] = useState<any[]>([]);
  
  // Admin state
  const [dataQuality, setDataQuality] = useState<any>(null);
  
  // Lounges state
  const [lounges, setLounges] = useState<any[]>([]);
  
  // Offers state
  const [selectedOfferCard, setSelectedOfferCard] = useState<string>('');
  const [liveOffers, setLiveOffers] = useState<any[]>([]);
  const [loadingOffers, setLoadingOffers] = useState(false);

  // Analyzer state
  const [analyzerMode, setAnalyzerMode] = useState<'paste' | 'upload'>('paste');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [uploadedFileName, setUploadedFileName] = useState('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);

  useEffect(() => { fetchCards(); checkGeminiStatus(); loadAccount(); }, []);
  useEffect(() => { if (activeTab === 'transfers') fetchTransfers(); }, [activeTab]);
  useEffect(() => { if (activeTab === 'admin') fetchDataQuality(); }, [activeTab]);
  useEffect(() => { if (activeTab === 'lounges') fetchLounges(); }, [activeTab]);

  useEffect(() => { setVisibleCards(24); }, [searchQuery, selectedBank, selectedTier]);
  useEffect(() => { setFeatureError(''); setPickerSearch(''); }, [activeTab]);
  const loadAccount = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {credentials:'include'});
      if (res.ok) {
        const user = await res.json();
        const wallet = await fetch(`${API_BASE}/auth/wallet`, {credentials:'include'});
        if (!wallet.ok) throw new Error();
        setWalletCards((await wallet.json()).card_slugs || []);
        setAccount(user);
      } else if (res.status === 401) {
        setAccount(null); setWalletCards(readGuestWallet());
      } else throw new Error();
    } catch { setFeatureError('Account service unavailable.'); }
    finally { setAuthReady(true); }
  };
  const submitAuth = async (event: React.FormEvent) => {
    event.preventDefault(); setAuthBusy(true); setFeatureError('');
    try {
      const res = await fetch(`${API_BASE}/auth/${registerMode?'register':'login'}`, {method:'POST', credentials:'include', headers:{'Content-Type':'application/json'}, body:JSON.stringify({email:authEmail,password:authPassword,full_name:authName})});
      if (!res.ok) throw new Error('Login or registration failed. Check your email and password.');
      setAuthPassword(''); setPolicyDocumentId(null); setPolicyAnswer(null); setAnalyzerFindings([]); setGeminiAnalysis(null);
      await loadAccount();
    } catch (e) { setFeatureError(e instanceof Error ? e.message : 'Authentication failed.'); }
    finally { setAuthBusy(false); }
  };
  const deleteAccount = async () => {
    if (!authPassword || !window.confirm('Delete your account, wallet and uploaded policies permanently?')) return;
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {method:'DELETE',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:authPassword})});
      if (!res.ok) throw new Error();
      setAuthPassword(''); setAccount(null); setWalletCards(readGuestWallet()); setPolicyDocumentId(null); setPolicyAnswer(null); setAnalyzerFindings([]); setGeminiAnalysis(null);
    } catch { setFeatureError('Account deletion failed. Check your password.'); }
  };
  const signOut = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/logout`, {method:'POST',credentials:'include'});
      if (!res.ok) throw new Error();
      setAccount(null); setWalletCards(readGuestWallet()); setPolicyDocumentId(null); setPolicyAnswer(null); setAnalyzerFindings([]); setGeminiAnalysis(null);
    } catch { setFeatureError('Sign out failed. Try again.'); }
  };
  const updateWallet = async (next: string[]) => {
    if (!authReady) return;
    if (!account) { setWalletCards(next); return; }
    try {
      const res = await fetch(`${API_BASE}/auth/wallet`, {method:'PUT',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({card_slugs:next})});
      if (!res.ok) throw new Error();
      setWalletCards((await res.json()).card_slugs);
    } catch { setFeatureError('Could not save wallet.'); }
  };
  const runRecommendations = async () => {
    setFeatureError(''); setRecommendations(null);
    try {
      const res = await fetch(`${API_BASE}/recommendations`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({monthly_spending:calcSpending, monthly_income_inr:income, annual_fee_tolerance_inr:feeBudget, existing_card_slugs:walletCards})});
      if (!res.ok) throw new Error('Recommendations unavailable');
      setRecommendations((await res.json()).recommendations || []);
    } catch { setFeatureError('Could not calculate recommendations.'); }
  };
  const convertTransfers = async () => {
    setFeatureError('');
    try {
      const res = await fetch(`${API_BASE}/transfers/convert?points=${transferPoints}`);
      if (!res.ok) throw new Error();
      setConversion((await res.json()).top_value_redemption_options || []);
    } catch { setFeatureError('Could not convert points.'); }
  };
  const searchCityLounges = async () => {
    setFeatureError(''); setLoungeResults(null);
    try {
      const res = await fetch(`${API_BASE}/tavily/lounges?city=${encodeURIComponent(loungeCity)}&card_name=${encodeURIComponent(loungeCard)}`);
      if (!res.ok) throw new Error();
      setLoungeResults((await res.json()).lounges || []);
    } catch { setFeatureError('City search requires a configured Tavily service. Card rules are available below.'); }
  };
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
    setGeminiAnalysis(null);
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
    setFeatureError("");
    try {
      const res = await fetch(`${API_BASE}/rewards/calculate`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ card_slug: selectedCalcCard, monthly_spending: calcSpending })
      });
      if (res.ok) { setCalcResult(await res.json()); } else { setFeatureError("Reward estimate unavailable."); }
    } catch (e) { console.error(e); }
  };

  const handleAnalyzePolicy = async () => {
    if (!uploadedPolicyText.trim()) return;
    setIsAnalyzing(true);
    setPolicyDocumentId(null);
    setPolicyAnswer(null);
    setGeminiAnalysis(null);
    setAnalyzerFindings([]);
    try {
      const isRawPDF = uploadedPolicyText.includes('%PDF-') && uploadedPolicyText.includes('endobj');
      
      if (isRawPDF) {
        alert('Raw PDF binary detected. Please use the "Upload PDF" button instead, or paste readable text only.');
        setIsAnalyzing(false);
        return;
      }
      
      const res = await fetch(`${API_BASE}/policies/analyze-text`, { credentials: 'include',
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: uploadedPolicyText, card_name: 'Uploaded Card', cloud_ai: cloudAI })
      });
      
      if (res.ok) {
        const data = await res.json();
        setGeminiAnalysis(data.gemini_analysis);
        setPolicyDocumentId(data.document_id || null);
        setPolicyAnswer(null);
        setAnalyzerFindings(data.findings || []);
        if (data.pros_cons) {
          const findings: { severity: string; title: string; explanation: string; category: string }[] = [];
          if (data.pros_cons.pros) {
            data.pros_cons.pros.forEach((pro: string) => {
              findings.push({ severity: 'INFO', title: pro, explanation: '', category: 'pro' });
            });
          }
          if (data.pros_cons.cons) {
            data.pros_cons.cons.forEach((con: string) => {
              findings.push({ severity: 'WARNING', title: con, explanation: '', category: 'con' });
            });
          }
          setAnalyzerFindings(findings);
        }
      } else {
        const err = await res.json();
        alert(err.detail || 'Analysis failed');
      }
    } catch (e) { 
      console.error(e);
      alert('Analysis failed. Please try again.');
    } finally { 
      setIsAnalyzing(false); 
    }
  };

  const handlePdfUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    
    setPolicyDocumentId(null); setPolicyAnswer(null);
    setUploadedFile(file);
    setUploadedFileName(file.name);
    setIsAnalyzing(true);
    setIsUploading(true);
    setUploadProgress(0);
    setGeminiAnalysis(null);
    setAnalyzerFindings([]);
    
    const formData = new FormData();
    formData.append('file', file);
    
    const xhr = new XMLHttpRequest();
    
    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) {
        const percent = Math.round((event.loaded / event.total) * 100);
        setUploadProgress(percent);
      }
    });
    
    xhr.addEventListener('load', async () => {
      if (xhr.status === 200) {
        const data = JSON.parse(xhr.responseText);
        setAnalyzerFindings(data.findings || []);
        setPolicyDocumentId(data.document_id || null);
        setPolicyAnswer(null);
        setIsUploading(false);
        
        if (cloudAI && geminiAvailable && data.document_id) {
          const geminiRes = await fetch(`${API_BASE}/policies/analyze-with-gemini`, { credentials: 'include',
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ document_id: data.document_id, card_name: 'Uploaded Card', cloud_ai: true })
          });
          if (geminiRes.ok) {
            const geminiData = await geminiRes.json();
            setGeminiAnalysis(geminiData.gemini_analysis);
          }
        }
      } else {
        const err = JSON.parse(xhr.responseText || '{}');
        alert(err.detail || 'Upload failed');
        setIsUploading(false);
      }
      setIsAnalyzing(false);
    });
    
    xhr.addEventListener('error', () => {
      console.error('Upload error');
      alert('Upload failed. Please try again.');
      setIsUploading(false);
      setIsAnalyzing(false);
    });
    
    xhr.open('POST', `${API_BASE}/policies/upload`);
    xhr.withCredentials = true;
    xhr.send(formData);
  };

  const deletePolicy = async () => {
    if (!policyDocumentId) return;
    try {
      const res = await fetch(`${API_BASE}/policies/${policyDocumentId}`, {method:'DELETE',credentials:'include'});
      if (!res.ok) throw new Error();
      setPolicyDocumentId(null); setPolicyAnswer(null); setAnalyzerFindings([]); setGeminiAnalysis(null); setUploadedFileName(''); setUploadedFile(null); setUploadedPolicyText('');
    } catch { setFeatureError('Could not delete the policy. Try again.'); }
  };
  const askPolicy = async () => {
    if (!policyDocumentId || !policyQuestion.trim()) return;
    setAskingPolicy(true);
    setPolicyAnswer(null);
    try {
      const res = await fetch(`${API_BASE}/policies/ask`, { credentials: 'include',
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ document_id: policyDocumentId, question: policyQuestion, cloud_ai: cloudAI })
      });
      const data = await res.json();
      if (res.ok) setPolicyAnswer(data);
      else alert(data.detail || 'Policy question failed');
    } catch (e) {
      console.error(e);
      alert('Policy question failed. Please try again.');
    } finally { setAskingPolicy(false); }
  };

  const runComparison = async () => {
    if (compareSlugs.length < 2) { setFeatureError("Select at least two cards."); return; }
    setFeatureError("");
    try {
      const qs = compareSlugs.map(s => `slugs=${s}`).join('&');
      const res = await fetch(`${API_BASE}/comparison?${qs}`);
      if (res.ok) { setCompareResult(await res.json()); } else { setFeatureError("Select at least two valid cards."); }
    } catch (e) { console.error(e); }
  };

  const runPortfolio = async () => {
    setFeatureError("");
    try {
      const res = await fetch(`${API_BASE}/portfolio/optimize`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ existing_card_slugs: portfolioSlugs, monthly_spending: calcSpending })
      });
      if (res.ok) { const result = await res.json(); if(result.error) {setFeatureError(result.error);setPortfolioResult(null);} else setPortfolioResult(result); } else { setFeatureError("Portfolio estimate unavailable."); }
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

  const fetchLiveOffers = async (cardName: string) => {
    if (!cardName) return;
    setLoadingOffers(true);
    try {
      const res = await fetch(`${API_BASE}/tavily/offers?card_name=${encodeURIComponent(cardName)}`);
      if (res.ok) {
        const data = await res.json();
        setLiveOffers(data.offers || []);
      } else {
        setLiveOffers([]);
      }
    } catch (e) { 
      console.error("Failed to fetch offers:", e);
      setLiveOffers([]);
    }
    setLoadingOffers(false);
  };

  const addToWallet = (slug: string) => {
    if (!walletCards.includes(slug)) {
      void updateWallet([...walletCards, slug]);
    }
    setShowCardPicker(false);
  };

  const removeFromWallet = (slug: string) => {
    void updateWallet(walletCards.filter(s => s !== slug));
  };

  const walletCardObjects = cards.filter(c => walletCards.includes(c.slug));

  const filteredCards = cards.filter(c => {
    const matchesSearch = c.name.toLowerCase().includes(searchQuery.toLowerCase()) || c.bank_name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesBank = selectedBank === 'ALL' || c.bank_code === selectedBank;
    const matchesTier = selectedTier === 'ALL' || c.tier === selectedTier;
    return matchesSearch && matchesBank && matchesTier;
  });

  return (
    <div className="min-h-screen bg-[#0A0E17] text-slate-100 flex flex-col">
      <header className="sticky top-0 z-50 glass-panel border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-col items-start gap-2">
          <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('explorer')}>
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-500 to-cyan-500 flex items-center justify-center"><CreditCard className="w-6 h-6 text-slate-950 font-bold" /></div>
            <div><span className="text-xl font-extrabold tracking-tight text-white">Cred<span className="gradient-text">Intel</span></span><span className="block text-[10px] text-emerald-400 font-semibold tracking-wider uppercase">Indian Financial Intelligence</span></div>
          </div>
          <nav className="flex items-center gap-1 overflow-x-auto w-full">
            {[
              { id: 'explorer', label: 'Explorer', icon: Compass },
              { id: 'wallet', label: 'My Wallet', icon: Wallet },
              { id: 'compare', label: 'Compare', icon: Repeat },
              { id: 'portfolio', label: 'Portfolio', icon: PieChart },
              { id: 'recommendations', label: 'Recommendations', icon: Star },
              { id: 'lounges', label: 'Lounges', icon: Plane },
              { id: 'calculator', label: 'Calculator', icon: Calculator },
              { id: 'analyzer', label: 'AI Analyzer', icon: Brain },
              { id: 'offers', label: 'Offers', icon: Tag },
              { id: 'transfers', label: 'Transfers', icon: Plane },
              { id: 'admin', label: 'Quality', icon: ShieldCheck },
              { id: 'account', label: account ? 'Account' : 'Sign in', icon: ShieldCheck },
            ].map(tab => {
              const Icon = tab.icon;
              return (<button key={tab.id} onClick={() => setActiveTab(tab.id as any)} className={`shrink-0 flex items-center space-x-2 px-3 py-2 rounded-lg text-sm font-medium transition-all ${activeTab === tab.id ? 'bg-slate-800 text-emerald-400 border border-slate-700 shadow-inner' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'}`}><Icon className="w-4 h-4" /><span>{tab.label}</span></button>);
            })}
          </nav>
          {geminiAvailable && (
            <div className="hidden lg:flex items-center space-x-2 px-3 py-1.5 rounded-full bg-purple-500/10 border border-purple-500/30 text-purple-300 text-xs font-semibold">
              <Brain className="w-4 h-4 text-purple-400" /><span>AI configured</span>
            </div>
          )}
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {featureError && <p role="alert" className="text-amber-300 mb-4">{featureError}</p>}

        {activeTab === 'wallet' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-black text-white flex items-center space-x-2"><Wallet className="w-6 h-6 text-emerald-400" /><span>My Wallet</span></h2>
                <p className="text-slate-400 text-sm mt-1">Select your cards to track offers, rewards, and optimizations</p>
              </div>
              <button onClick={() => setShowCardPicker(true)} className="flex items-center space-x-2 px-4 py-2 rounded-xl bg-emerald-500 text-slate-950 font-bold hover:bg-emerald-400 transition-all">
                <Plus className="w-4 h-4" /><span>Add Card</span>
              </button>
            </div>
            {showCardPicker && (
              <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
                <div className="glass-panel max-w-2xl w-full p-6 rounded-3xl max-h-[80vh] overflow-y-auto relative">
                  <button onClick={() => setShowCardPicker(false)} className="absolute top-4 right-4 text-slate-400 hover:text-white"><X className="w-5 h-5" /></button>
                  <h3 className="text-xl font-bold text-white mb-4">Add Card to Wallet</h3>
                  <input type="text" placeholder="Search cards..." value={walletSearch} onChange={e => setWalletSearch(e.target.value)} className="w-full px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500 mb-4" />
                  <div className="space-y-2">
                    {cards.filter(c => c.name.toLowerCase().includes(walletSearch.toLowerCase()) && !walletCards.includes(c.slug)).slice(0, 20).map(c => (
                      <div key={c.id} onClick={() => addToWallet(c.slug)} className="p-3 rounded-xl bg-slate-900 border border-slate-800 hover:border-emerald-500 cursor-pointer flex items-center justify-between">
                        <div><span className="font-bold text-white">{c.name}</span><span className="text-xs text-slate-400 ml-2">{c.bank_name}</span></div>
                        <span className="text-xs text-emerald-400">+ Add</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
            {walletCardObjects.length === 0 ? (
              <div className="glass-panel p-12 rounded-3xl text-center">
                <Wallet className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <h3 className="text-xl font-bold text-white mb-2">Your wallet is empty</h3>
                <p className="text-slate-400 mb-6">Add your credit cards to track offers, calculate rewards, and optimize spending</p>
                <button onClick={() => setShowCardPicker(true)} className="px-6 py-3 rounded-xl bg-emerald-500 text-slate-950 font-bold">Add Your First Card</button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {walletCardObjects.map(c => (
                  <div key={c.id} className="glass-panel p-5 rounded-2xl relative group">
                    <button onClick={() => removeFromWallet(c.slug)} className="absolute top-3 right-3 text-slate-500 hover:text-red-400 opacity-0 group-hover:opacity-100 transition-opacity"><Trash2 className="w-4 h-4" /></button>
                    <div className="flex items-start justify-between mb-3">
                      <div><span className="text-xs font-bold text-emerald-400">{c.bank_name}</span><h3 className="text-lg font-bold text-white">{c.name}</h3></div>
                    </div>
                    {c.current_version && (
                      <div className="space-y-1 text-xs text-slate-400">
                        <div className="flex justify-between"><span>Annual Fee:</span><span className="text-white">₹{c.current_version.annual_fee.toLocaleString('en-IN')}</span></div>
                        <div className="flex justify-between"><span>Forex:</span><span className="text-emerald-400">{c.current_version.forex_markup_percent == null ? "Unknown" : `${c.current_version.forex_markup_percent}%`}</span></div>
                      </div>
                    )}
                    <div className="mt-3 pt-3 border-t border-slate-800 flex gap-2">
                      <button onClick={() => handleCardClick(c.slug)} className="text-xs text-purple-400 hover:text-purple-300">AI Analysis</button>
                      <button onClick={() => { setSelectedOfferCard(c.name); fetchLiveOffers(c.name); setActiveTab('offers'); }} className="text-xs text-amber-400 hover:text-amber-300">View Offers</button>
                    </div>
                  </div>
                ))}
              </div>
            )}
            {walletCardObjects.length > 0 && (
              <div className="glass-panel p-6 rounded-3xl">
                <h3 className="text-lg font-bold text-white mb-4">Wallet Summary</h3>
                <button className="text-emerald-400 mb-4" onClick={() => { setPortfolioSlugs(walletCards); setActiveTab("portfolio"); }}>Optimize my wallet</button> <button className="text-cyan-400 mb-4" onClick={() => setActiveTab("recommendations")}>Find additional cards</button>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Total Annual Fees</span><span className="text-xl font-bold text-white">₹{walletCardObjects.reduce((sum, c) => sum + (c.current_version?.annual_fee || 0), 0).toLocaleString('en-IN')}</span></div>
                  <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Known forex average</span><span className="text-xl font-bold text-emerald-400">{(() => { const values = walletCardObjects.map(c => c.current_version?.forex_markup_percent).filter((v): v is number => typeof v === "number" && v >= 0); return values.length ? (values.reduce((a,b)=>a+b,0)/values.length).toFixed(2)+"%" : "Unknown"; })()}</span></div>
                  <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Cards in Wallet</span><span className="text-xl font-bold text-cyan-400">{walletCardObjects.length}</span></div>
                  <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Spending fit</span><span className="text-sm font-bold text-amber-400">Not assessed</span></div>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'analyzer' && (
          <div className="space-y-6">
            <div className="glass-panel p-8 rounded-3xl space-y-6">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-center"><Brain className="w-5 h-5 text-purple-400" /></div>
                <div><h2 className="text-2xl font-black text-white">AI Policy Analyzer</h2><p className="text-slate-400 text-xs">Upload public issuer policy text to find possible clauses and their sources.</p></div>
              </div>
              <p className="text-sm text-amber-300">Public issuer policies only. Do not upload bank statements, card numbers or personal records. Policies are automatically removed after the configured retention period (24 hours by default).</p>
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={cloudAI} disabled={!geminiAvailable} onChange={e=>setCloudAI(e.target.checked)}/> Allow sending policy excerpts and questions to Google Gemini for this analysis (optional).</label>
              {!geminiAvailable && (
                <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-sm"><AlertTriangle className="w-4 h-4 inline mr-2" />Gemini AI not configured.</div>
              )}
              <div className="flex gap-2 mb-4">
                <button onClick={() => setAnalyzerMode('paste')} className={`px-4 py-2 rounded-lg text-sm font-semibold ${analyzerMode === 'paste' ? 'bg-purple-500/20 text-purple-300 border border-purple-500/30' : 'bg-slate-800 text-slate-400 border border-slate-700'}`}>Paste Text</button>
                <button onClick={() => setAnalyzerMode('upload')} className={`px-4 py-2 rounded-lg text-sm font-semibold ${analyzerMode === 'upload' ? 'bg-purple-500/20 text-purple-300 border border-purple-500/30' : 'bg-slate-800 text-slate-400 border border-slate-700'}`}>Upload PDF</button>
              </div>
              {analyzerMode === 'paste' && (
                <>
                  <textarea rows={8} placeholder={"Paste your card's MITC, Terms & Conditions, or Fee Schedule here...\n\nTip: Copy text from PDF manually (Ctrl+A, Ctrl+C) and paste here for best results."} value={uploadedPolicyText} onChange={e => setUploadedPolicyText(e.target.value)} className="w-full p-4 rounded-2xl bg-slate-900 border border-slate-800 text-slate-200 text-sm focus:outline-none focus:border-purple-500" />
                  <div className="flex gap-4 mt-4">
                    <button onClick={handleAnalyzePolicy} disabled={isAnalyzing || !uploadedPolicyText.trim()} className="px-6 py-3 rounded-xl bg-gradient-to-r from-purple-500 to-purple-600 text-white font-extrabold flex items-center space-x-2 disabled:opacity-50">
                      {isAnalyzing ? <Loader className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
                      <span>{isAnalyzing ? 'Analyzing policy...' : 'Analyze policy'}</span>
                    </button>
                  </div>
                </>
              )}
              {analyzerMode === 'upload' && (
                <div className="space-y-4">
                  <div className="p-8 rounded-2xl border-2 border-dashed border-slate-700 bg-slate-900/50 text-center">
                    <Upload className="w-12 h-12 text-slate-500 mx-auto mb-3" />
                    <p className="text-slate-400 mb-2">Upload your card's policy PDF (up to 100 pages)</p>
                    <p className="text-xs text-slate-500 mb-4">Extract readable policy text and highlight possible clauses.</p>
                    <input type="file" accept=".pdf,.txt,.docx" onChange={handlePdfUpload} className="block mx-auto text-sm text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-sm file:font-semibold file:bg-purple-500 file:text-white hover:file:bg-purple-600 file:cursor-pointer" />
                  </div>
                  {isUploading && (
                    <div className="space-y-2 mt-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-purple-300 flex items-center gap-2"><Loader className="w-3 h-3 animate-spin" /> Uploading...</span>
                        <span className="text-purple-400 font-bold">{uploadProgress}%</span>
                      </div>
                      <div className="w-full h-3 rounded-full bg-slate-800 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-purple-500 to-purple-400 transition-all duration-300" style={{ width: `${uploadProgress}%` }} />
                      </div>
                      <p className="text-xs text-slate-500">{uploadProgress < 100 ? `Uploading ${uploadedFileName}...` : 'Processing with AI...'}</p>
                    </div>
                  )}
                  {uploadedFileName && !isUploading && (
                    <div className="flex items-center justify-between p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
                      <span className="text-sm text-emerald-300">📄 {uploadedFileName}</span>
                      <button onClick={() => { setUploadedFileName(''); setUploadedFile(null); setAnalyzerFindings([]); setGeminiAnalysis(null); setPolicyDocumentId(null); setPolicyAnswer(null); }} className="text-slate-400 hover:text-red-400"><X className="w-4 h-4" /></button>
                    </div>
                  )}
                </div>
              )}
            </div>
            {policyDocumentId && (
              <div className="glass-panel p-8 rounded-3xl space-y-5 border border-cyan-500/20">
                <div>
                  <h3 className="text-lg font-black text-white flex items-center gap-2"><Search className="w-5 h-5 text-cyan-400" />Policy Q&A — RAG</h3>
                <button onClick={deletePolicy} className="text-red-400 text-sm">Delete uploaded policy</button>
                  <p className="text-xs text-slate-400 mt-1">Questions are answered from retrieved passages of the uploaded document, with page citations.</p>
                </div>
                <div className="flex flex-col md:flex-row gap-3">
                  <input value={policyQuestion} onChange={e => setPolicyQuestion(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') askPolicy(); }} className="flex-1 px-4 py-3 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 focus:outline-none focus:border-cyan-500" placeholder="Ask about fees, rewards, lounge rules, exclusions..." />
                  <button onClick={askPolicy} disabled={askingPolicy || !policyQuestion.trim()} className="px-6 py-3 rounded-xl bg-cyan-500 text-slate-950 font-extrabold disabled:opacity-50">{askingPolicy ? 'Searching policy...' : 'Ask Policy'}</button>
                </div>
                {policyAnswer && (
                  <div className="space-y-4">
                    <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800">
                      <div className="text-sm text-slate-200 whitespace-pre-wrap leading-6">{policyAnswer.answer}</div>
                    </div>
                    {policyAnswer.citations?.length > 0 && (
                      <div>
                        <h4 className="text-sm font-bold text-cyan-300 mb-2">Sources from your PDF</h4>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          {policyAnswer.citations.map((c: any, i: number) => (
                            <div key={i} className="p-4 rounded-xl bg-cyan-500/5 border border-cyan-500/20">
                              <div className="text-xs font-bold text-cyan-400">Page {c.page_number} · relevance {Math.round((c.relevance || 0) * 100)}%</div>
                              <p className="text-xs text-slate-400 mt-2 line-clamp-4">{c.text_span}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {geminiAnalysis && (
              <div className="glass-panel p-8 rounded-3xl space-y-4">
                <h3 className="text-lg font-bold text-white flex items-center space-x-2"><Sparkles className="w-5 h-5 text-purple-400" /><span>Gemini AI Analysis</span></h3>
                {geminiAnalysis.hidden_charges && geminiAnalysis.hidden_charges.length > 0 && (
                  <div><h4 className="font-bold text-red-400 mb-2">⚠️ Hidden Charges</h4><ul className="space-y-1">{geminiAnalysis.hidden_charges.map((h: string, i: number) => <li key={i} className="text-sm text-slate-300">• {h}</li>)}</ul></div>
                )}
                {geminiAnalysis.fees && (
                  <div><h4 className="font-bold text-amber-400 mb-2">💰 Fees</h4>
                    <div className="grid grid-cols-2 gap-2 text-sm">
                      {geminiAnalysis.fees.joining_fee && <div className="p-2 rounded bg-slate-900"><span className="text-slate-400">Joining:</span> <span className="text-white">{geminiAnalysis.fees.joining_fee}</span></div>}
                      {geminiAnalysis.fees.annual_fee && <div className="p-2 rounded bg-slate-900"><span className="text-slate-400">Annual:</span> <span className="text-white">{geminiAnalysis.fees.annual_fee}</span></div>}
                      {geminiAnalysis.fees.forex_markup && <div className="p-2 rounded bg-slate-900"><span className="text-slate-400">Forex:</span> <span className="text-white">{geminiAnalysis.fees.forex_markup}</span></div>}
                    </div>
                  </div>
                )}
                {geminiAnalysis.key_benefits && (
                  <div><h4 className="font-bold text-emerald-400 mb-2">✅ Key Benefits</h4><ul className="space-y-1">{geminiAnalysis.key_benefits.map((b: string, i: number) => <li key={i} className="text-sm text-slate-300">• {b}</li>)}</ul></div>
                )}
              </div>
            )}
            {analyzerFindings.length > 0 && (
              <div className="glass-panel p-8 rounded-3xl">
                <h3 className="text-lg font-black text-white mb-4 flex items-center space-x-2"><AlertTriangle className="w-5 h-5 text-amber-400" /><span>Possible Fine Print Clauses ({analyzerFindings.length})</span></h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {analyzerFindings.map((f, idx) => (
                    <div key={idx} className="p-5 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${f.severity === 'CRITICAL' ? 'bg-red-500/10 text-red-400' : f.severity === 'WARNING' || f.severity === 'IMPORTANT' ? 'bg-amber-500/10 text-amber-400' : 'bg-blue-500/10 text-blue-400'}`}>{f.severity}</span>
                      </div>
                      <h4 className="font-extrabold text-white text-sm">{f.title}</h4>
                      {f.explanation && <p className="text-xs text-slate-300">{f.explanation}</p>}
                      {f.excerpt_text && <blockquote className="text-xs text-cyan-200 border-l border-cyan-600 pl-2">Page/section {f.page_number}: {f.excerpt_text}</blockquote>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'offers' && (
          <div className="space-y-6">
            <div className="glass-panel p-6 rounded-3xl">
              <h2 className="text-2xl font-black text-white mb-4 flex items-center space-x-2"><Tag className="w-6 h-6 text-amber-400" /><span>Offer search</span></h2>
              <p className="text-slate-400 text-sm mb-4">Select a card to find unverified offer search results. Check current issuer terms.</p>
              <select value={selectedOfferCard} onChange={e => { setSelectedOfferCard(e.target.value); fetchLiveOffers(e.target.value); }} className="w-full px-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200">
                <option value="">Select a card...</option>
                {cards.map(c => <option key={c.slug} value={c.name}>{c.name}</option>)}
              </select>
            </div>
            {loadingOffers ? (
              <div className="glass-panel p-12 rounded-3xl text-center"><Loader className="w-8 h-8 animate-spin text-emerald-400 mx-auto" /></div>
            ) : liveOffers.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {liveOffers.map((offer, idx) => (
                  <div key={idx} className="glass-panel p-5 rounded-2xl border border-amber-500/20">
                    <div className="flex items-center justify-between mb-2"><span className={`text-xs font-bold ${offer.live ? 'text-emerald-400' : 'text-amber-400'}`}>{offer.source === 'tavily' ? 'Web search result' : 'Reference offer'}</span><span className={`text-xs flex items-center ${offer.live ? 'text-emerald-400' : 'text-amber-400'}`}><Clock className="w-3 h-3 mr-1" />{offer.source || 'fallback'}</span></div>
                    <h3 className="text-lg font-bold text-white">{offer.merchant}</h3>
                    <p className="text-sm text-slate-300 my-2">{offer.offer?.slice(0, 180) || offer.conditions || offer.terms}</p>{!offer.live && <p className="text-[10px] text-amber-400 mt-2">Unverified result — check issuer terms and expiry.</p>}
                    {typeof offer.url === "string" && /^https?:\/\//i.test(offer.url) && <a href={offer.url} target="_blank" rel="noopener noreferrer" className="text-xs text-emerald-400 hover:text-emerald-300">View Details →</a>}
                  </div>
                ))}
              </div>
            ) : selectedOfferCard && (
              <div className="glass-panel p-12 rounded-3xl text-center"><Tag className="w-12 h-12 text-slate-600 mx-auto mb-3" /><p className="text-slate-400">No live offers found for this card</p></div>
            )}
          </div>
        )}

        {activeTab === 'explorer' && (
          <>
            <div className="relative mb-12 p-8 sm:p-12 rounded-3xl glass-panel border border-slate-800 overflow-hidden">
              <h1 className="text-4xl sm:text-5xl font-black tracking-tight text-white mb-4 leading-tight">Your credit cards. <br /><span className="gradient-text">Finally understood.</span></h1>
              <p className="text-slate-300 text-lg mb-8">See what your cards really cost, what the fine print hides, and how to get maximum value.</p>
            </div>
            <div className="space-y-6">
              <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
                <div className="relative w-full sm:w-96"><Search className="absolute left-3.5 top-3.5 w-4 h-4 text-slate-400" /><input type="text" placeholder="Search cards..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500" /></div>
                <div className="flex gap-2">
                  <select value={selectedBank} onChange={e => setSelectedBank(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 text-sm"><option value="ALL">All Banks</option>{[...new Map(cards.map(c=>[c.bank_code,c.bank_name])).entries()].sort((a,b)=>a[1].localeCompare(b[1])).map(([code,name])=><option key={code} value={code}>{name}</option>)}</select>
                  <select value={selectedTier} onChange={e => setSelectedTier(e.target.value)} className="px-3.5 py-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-300 text-sm"><option value="ALL">All Tiers</option><option value="ULTRA_PREMIUM">Ultra Premium</option><option value="PREMIUM">Premium</option><option value="MID_TIER">Mid Tier</option><option value="ENTRY">Entry</option></select>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {filteredCards.slice(0, visibleCards).map(c => (
                  <div key={c.id} onClick={() => handleCardClick(c.slug)} className="glass-panel glass-panel-hover p-6 rounded-2xl cursor-pointer">
                    <div className="flex items-center justify-between mb-4"><span className="text-xs font-bold px-2.5 py-1 rounded-md bg-slate-800 text-slate-300 border border-slate-700">{c.bank_name}</span><span className="text-[10px] font-extrabold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">{c.tier.replace('_', ' ')}</span></div>
                    <h3 className="text-lg font-extrabold text-white mb-2">{c.name}</h3>
                    {c.current_version && (<div className="space-y-2 mt-4 text-xs text-slate-300"><div className="flex justify-between"><span className="text-slate-400">Annual Fee:</span><span className="font-semibold text-white">₹{c.current_version.annual_fee.toLocaleString('en-IN')}</span></div></div>)}
                  </div>
                ))}
              </div>
              <p className="text-sm text-slate-400">Showing {Math.min(visibleCards, filteredCards.length)} of {filteredCards.length} cards</p>
              {visibleCards < filteredCards.length && <button className="text-emerald-400" onClick={() => setVisibleCards(v=>v+24)}>Load more cards</button>}
            </div>
          </>
        )}

        {activeTab === 'card-detail' && selectedCardDetail && (
          <div className="space-y-6">
            <button onClick={() => setActiveTab('explorer')} className="flex items-center space-x-2 text-slate-400 hover:text-white"><ChevronRight className="w-4 h-4 rotate-180" /><span>Back</span></button>
            <div className="glass-panel p-8 rounded-3xl">
              <div className="flex items-start justify-between mb-6">
                <div><span className="text-xs font-bold text-emerald-400 tracking-wider uppercase mb-1 block">{selectedCardDetail.bank} • {selectedCardDetail.tier}</span><h2 className="text-3xl font-black text-white">{selectedCardDetail.name}</h2></div>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-8">
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Annual Fee</span><span className="text-xl font-bold text-white">₹{selectedCardDetail.fees.annual_fee?.toLocaleString('en-IN')}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Forex</span><span className="text-xl font-bold text-emerald-400">{selectedCardDetail.fees.forex_markup_percent == null || selectedCardDetail.fees.forex_markup_percent < 0 ? "Unknown" : `${selectedCardDetail.fees.forex_markup_percent}%`}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Joining Fee</span><span className="text-xl font-bold text-white">₹{selectedCardDetail.fees.joining_fee?.toLocaleString('en-IN')}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Fee Waiver</span><span className="text-xl font-bold text-cyan-400">₹{selectedCardDetail.fees.fee_waiver_threshold ? `${(selectedCardDetail.fees.fee_waiver_threshold / 100000).toFixed(1)}L` : 'N/A'}</span></div>
              </div>
              <div className="mb-8">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-bold text-white flex items-center space-x-2"><Brain className="w-5 h-5 text-purple-400" /><span>Card insights</span></h3>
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
                      <ul className="space-y-2">{aiInsights.pros?.map((pro: string, i: number) => <li key={i} className="text-sm text-slate-300 flex items-start space-x-2"><CheckCircle2 className="w-4 h-4 text-emerald-400 mt-0.5 flex-shrink-0" /><span>{pro}</span></li>)}</ul>
                    </div>
                    <div className="p-5 rounded-2xl bg-red-500/5 border border-red-500/20">
                      <h4 className="font-bold text-red-400 mb-3 flex items-center space-x-2"><ThumbsDown className="w-4 h-4" /><span>Disadvantages</span></h4>
                      <ul className="space-y-2">{aiInsights.cons?.map((con: string, i: number) => <li key={i} className="text-sm text-slate-300 flex items-start space-x-2"><AlertTriangle className="w-4 h-4 text-red-400 mt-0.5 flex-shrink-0" /><span>{con}</span></li>)}</ul>
                    </div>
                    {aiInsights.verdict && (
                      <div className="md:col-span-2 p-4 rounded-xl bg-slate-900 border border-slate-800">
                        <span className="text-xs text-slate-400 block mb-1">Catalogue summary</span>
                        <p className="text-white font-medium">{aiInsights.verdict}</p>
                        <div className="flex gap-4 mt-2 text-xs"><span className="text-emerald-400">Best for: {aiInsights.best_for}</span><span className="text-red-400">Not for: {aiInsights.not_for}</span></div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="p-8 rounded-2xl bg-slate-900/50 border border-slate-800 text-center">
                    <Brain className="w-12 h-12 text-slate-600 mx-auto mb-3" />
                    <p className="text-slate-400">No verified insights available.</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'calculator' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="glass-panel p-8 rounded-3xl space-y-6 lg:col-span-1">
              <h2 className="text-2xl font-black text-white">Spend Profile</h2>
              <select value={selectedCalcCard} onChange={e => setSelectedCalcCard(e.target.value)} className="w-full px-3 py-2.5 rounded-xl bg-slate-900 border border-slate-800 text-slate-200">{cards.map(c => <option key={c.slug} value={c.slug}>{c.name}</option>)}</select>
              {Object.entries(calcSpending).map(([cat, amt]) => (<div key={cat}><div className="flex justify-between text-xs font-bold text-slate-300 mb-1"><span>{cat}</span><span className="text-emerald-400">₹{amt.toLocaleString('en-IN')}/mo</span></div><input type="range" min="0" max="100000" step="5000" value={amt} onChange={e => setCalcSpending({ ...calcSpending, [cat]: Number(e.target.value) })} className="w-full accent-emerald-500" /></div>))}
              <button onClick={runCalculator} className="w-full py-3.5 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950 font-extrabold">Calculate</button>
            </div>
            <div className="glass-panel p-8 rounded-3xl lg:col-span-2">
              {calcResult ? (
                <div className="space-y-6">
                  <h3 className="text-xl font-extrabold text-white">Estimated results</h3>
                  <p className="text-xs text-amber-300">{calcResult.estimate_notice}</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Annual Spend</span><span className="text-lg font-black text-white">₹{calcResult.annual_spending_total_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Annual Reward</span><span className="text-lg font-black text-emerald-400">₹{calcResult.annual_reward_monetary_value_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Effective Fee</span><span className="text-lg font-black text-slate-200">₹{calcResult.effective_annual_fee_inr?.toLocaleString('en-IN')}</span></div>
                    <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400 block">Net Value</span><span className="text-xl font-black gradient-text">₹{calcResult.net_annual_value_inr?.toLocaleString('en-IN')}</span></div>
                  </div>
                </div>
              ) : (<p className="text-slate-500 text-center py-16">Click Calculate to see results</p>)}
            </div>
          </div>
        )}

        {activeTab === 'compare' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Card Comparison</h2>
            <input aria-label="Search comparison cards" placeholder="Search cards" value={pickerSearch} onChange={e=>setPickerSearch(e.target.value)} className="p-3 rounded-xl bg-slate-900 w-full"/>
            <div className="flex gap-2 flex-wrap max-h-64 overflow-y-auto">{cards.filter(c => compareSlugs.includes(c.slug) || c.name.toLowerCase().includes(pickerSearch.toLowerCase())).map(c => (<button key={c.slug} onClick={() => setCompareSlugs(prev => prev.includes(c.slug) ? prev.filter(s => s !== c.slug) : [...prev, c.slug].slice(-3))} className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${compareSlugs.includes(c.slug) ? 'bg-emerald-500 text-slate-950' : 'bg-slate-800 text-slate-300'}`}>{c.name}</button>))}</div>
            <button onClick={runComparison} className="px-6 py-2.5 rounded-xl bg-emerald-500 text-slate-950 font-bold">Compare Selected</button>
            {compareResult && (
              <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-slate-800 text-slate-400"><th className="py-4 px-4">Feature</th>{compareResult.comparison.map((c: any) => <th key={c.slug} className="py-4 px-4 text-emerald-400">{c.name}</th>)}</tr></thead><tbody><tr className="border-b border-slate-800/60"><td className="py-3.5 px-4 text-slate-400">Annual Fee</td>{compareResult.comparison.map((c: any) => <td key={c.slug} className="py-3.5 px-4 font-bold text-white">₹{c.annual_fee.toLocaleString('en-IN')}</td>)}</tr><tr className="border-b border-slate-800/60"><td className="py-3.5 px-4 text-slate-400">Forex Markup</td>{compareResult.comparison.map((c: any) => <td key={c.slug} className="py-3.5 px-4 font-bold text-emerald-400">{c.forex_markup_percent == null || c.forex_markup_percent < 0 ? "Unknown" : `${c.forex_markup_percent}%`}</td>)}</tr></tbody></table></div>
            )}
          </div>
        )}

        {activeTab === 'portfolio' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Portfolio Optimizer</h2>
            <input aria-label="Search portfolio cards" placeholder="Search cards" value={pickerSearch} onChange={e=>setPickerSearch(e.target.value)} className="p-3 rounded-xl bg-slate-900 w-full"/>
            <p className="text-sm text-slate-400">Uses the monthly spend profile from Calculator.</p>
            <div className="flex gap-2 flex-wrap max-h-64 overflow-y-auto">{cards.filter(c => portfolioSlugs.includes(c.slug) || c.name.toLowerCase().includes(pickerSearch.toLowerCase())).map(c => (<button key={c.slug} onClick={() => setPortfolioSlugs(prev => prev.includes(c.slug) ? prev.filter(s => s !== c.slug) : [...prev, c.slug])} className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${portfolioSlugs.includes(c.slug) ? 'bg-emerald-500 text-slate-950' : 'bg-slate-800 text-slate-300'}`}>{c.name}</button>))}</div>
            <button onClick={runPortfolio} className="px-6 py-2.5 rounded-xl bg-emerald-500 text-slate-950 font-bold">Optimize</button>
            {portfolioResult && <div className="space-y-2"><p className="text-xs text-amber-300">{portfolioResult.estimate_notice}</p>{Object.entries(portfolioResult.best_card_per_category || {}).map(([category,r]:[string,any])=><p key={category} className="text-sm">{category}: {r.best_card_to_use} — ₹{r.monthly_reward_value_inr}/month</p>)}</div>}
            {portfolioResult && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400">Annual Rewards</span><span className="text-lg font-black text-emerald-400">₹{portfolioResult.optimized_annual_rewards_inr?.toLocaleString('en-IN')}</span></div>
                <div className="p-4 rounded-xl bg-slate-900 border border-slate-800"><span className="text-xs text-slate-400">Net Value</span><span className="text-xl font-black gradient-text">₹{portfolioResult.net_portfolio_annual_value_inr?.toLocaleString('en-IN')}</span></div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'transfers' && (
          <div className="glass-panel p-8 rounded-3xl space-y-6">
            <h2 className="text-2xl font-black text-white">Points Transfers</h2>
            <label className="text-sm">Points to convert <input type="number" min="0" value={transferPoints} onChange={e=>setTransferPoints(Number(e.target.value))} className="bg-slate-900 p-2 rounded"/></label> <button onClick={convertTransfers} className="text-emerald-400">Convert</button>
            {conversion && <div className="space-y-2">{conversion.length===0 && <p>No eligible transfers.</p>}{conversion.map((r,i)=><p key={i}>{r.card_name} → {r.transfer_partner}: {r.converted_partner_points} points (estimated ₹{r.estimated_value_inr})</p>)}</div>}
            <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b border-slate-800 text-slate-400"><th className="py-4 px-4">Card</th><th className="py-4 px-4">Partner</th><th className="py-4 px-4">Ratio</th><th className="py-4 px-4">Value/Point</th></tr></thead><tbody className="divide-y divide-slate-800">{transfers.map((t, i) => (<tr key={i}><td className="py-3.5 px-4 font-bold text-white">{t.card_name}</td><td className="py-3.5 px-4 text-emerald-400">{t.transfer_partner}</td><td className="py-3.5 px-4 font-mono">{t.transfer_ratio}</td><td className="py-3.5 px-4 font-bold text-emerald-400">₹{t.effective_inr_per_card_point}</td></tr>))}</tbody></table></div>
          </div>
        )}

        {activeTab === 'recommendations' && (
          <div className="glass-panel p-6 rounded-3xl space-y-4">
            <h2 className="text-2xl font-bold">Card recommendations</h2>
            <p className="text-slate-400 text-sm">Uses your Calculator spending profile and excludes cards already in your wallet. Not an approval prediction.</p>
            <label className="block">Monthly income (INR) <input type="number" min="0" value={income} onChange={e=>setIncome(Number(e.target.value))} className="bg-slate-900 p-2 rounded"/></label>
            <label className="block">Annual fee budget (INR) <input type="number" min="0" value={feeBudget} onChange={e=>setFeeBudget(Number(e.target.value))} className="bg-slate-900 p-2 rounded"/></label>
            <button onClick={runRecommendations} className="px-4 py-2 bg-emerald-500 text-slate-950 rounded">Find cards</button>
            {recommendations?.length===0 && <p>No matches for this profile.</p>}
            {recommendations?.map(r=><div key={r.card_slug} className="border border-slate-700 rounded-xl p-4"><button className="text-emerald-400 font-bold" onClick={()=>handleCardClick(r.card_slug)}>{r.card_name}</button><p>Estimated annual net value: ₹{r.expected_net_annual_value_inr}</p><p>{r.eligibility_status?.replace(/_/g,' ')}</p><p className="text-xs text-slate-400">{r.estimate_notice}</p></div>)}
          </div>
        )}
        {activeTab === 'lounges' && (
          <div className="glass-panel p-6 rounded-3xl space-y-4">
            <h2 className="text-2xl font-bold">Lounge access</h2>
            <input placeholder="City" value={loungeCity} onChange={e=>setLoungeCity(e.target.value)} className="bg-slate-900 p-2 rounded"/>
            <select value={loungeCard} onChange={e=>setLoungeCard(e.target.value)} className="bg-slate-900 p-2 rounded"><option value="">Select card</option>{cards.map(c=><option key={c.slug} value={c.name}>{c.name}</option>)}</select>
            <button disabled={!loungeCity.trim()||!loungeCard} onClick={searchCityLounges} className="text-emerald-400">Search city</button>
            {loungeResults && <div><p className="text-xs text-amber-300">Unverified web results; check official eligibility.</p>{loungeResults.length===0 && <p>No results.</p>}{loungeResults.map((r,i)=><div key={i} className="p-3 border-b border-slate-700"><p>{r.name}</p><p className="text-sm text-slate-400">{r.details}</p></div>)}</div>}
            <h3 className="font-bold">Catalogue lounge rules</h3>
            {lounges.filter(r=>!loungeCard||r.card_name===loungeCard).map((r,i)=><p key={i} className="text-sm">{r.card_name}: {r.lounge_type} — {r.free_visits_per_quarter} visits/quarter; qualifying spend ₹{r.spend_condition_amount_inr}</p>)}
          </div>
        )}
        {activeTab === 'account' && (
          <div className="glass-panel p-6 rounded-3xl max-w-lg space-y-4">
            <h2 className="text-2xl font-bold">{account ? 'Your account' : registerMode ? 'Create account' : 'Sign in'}</h2>
            {account ? <><p>{account.full_name}</p><p className="text-slate-400">{account.email}</p><p className="text-sm">Your card selections are saved to your account. Do not enter card numbers or statements containing personal information.</p><button onClick={signOut} className="text-emerald-400">Sign out</button><div className="border-t border-slate-700 pt-4"><label className="block text-sm">Confirm password to delete account <input type="password" autoComplete="current-password" value={authPassword} onChange={e=>setAuthPassword(e.target.value)} className="block w-full bg-slate-900 rounded p-2"/></label><button disabled={!authPassword} onClick={deleteAccount} className="text-red-400 mt-2">Delete account</button></div></> :
              <form onSubmit={submitAuth} className="space-y-4">
                {registerMode && <label className="block">Name <input required value={authName} onChange={e=>setAuthName(e.target.value)} className="block w-full bg-slate-900 rounded p-2"/></label>}
                <label className="block">Email <input required type="email" value={authEmail} onChange={e=>setAuthEmail(e.target.value)} className="block w-full bg-slate-900 rounded p-2"/></label>
                <label className="block">Password <input required type="password" minLength={registerMode?10:1} value={authPassword} onChange={e=>setAuthPassword(e.target.value)} className="block w-full bg-slate-900 rounded p-2"/></label>
                <button disabled={authBusy} type="submit" className="bg-emerald-500 text-slate-950 p-2 rounded">{registerMode?'Register':'Sign in'}</button>
                <button type="button" onClick={()=>setRegisterMode(v=>!v)} className="block text-emerald-400">{registerMode?'Already have an account? Sign in':'Create an account'}</button>
              </form>}
          </div>
        )}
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
