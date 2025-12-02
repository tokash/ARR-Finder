import { useState, useEffect } from 'react';
import { api, Company, CompanyDetail, Stats, LLMReport } from './lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { Skeleton } from '@/components/ui/skeleton';
import { TrendingUp, TrendingDown, Target, Shield, Zap, DollarSign, BarChart3, ArrowLeft, RefreshCw, Search, Filter } from 'lucide-react';

function App() {
  const [view, setView] = useState<'dashboard' | 'screener' | 'detail'>('dashboard');
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [stocks, setStocks] = useState<Company[]>([]);
  const [stockDetail, setStockDetail] = useState<CompanyDetail | null>(null);
  const [report, setReport] = useState<LLMReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [reportLoading, setReportLoading] = useState(false);
  const [searchTicker, setSearchTicker] = useState('');
  const [filters, setFilters] = useState({
    platform: '',
    recommendation: '',
    sortBy: 'overall_score',
  });

  useEffect(() => {
    loadStats();
    loadStocks();
  }, []);

  useEffect(() => {
    if (selectedTicker) {
      loadStockDetail(selectedTicker);
    }
  }, [selectedTicker]);

  const loadStats = async () => {
    try {
      const data = await api.getStats();
      setStats(data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    }
  };

  const loadStocks = async () => {
    setLoading(true);
    try {
      let data: Company[];
      
      // Use dedicated platform endpoint for reliable filtering
      if (filters.platform) {
        data = await api.getByPlatform(filters.platform);
        // Apply additional filters client-side if needed
        if (filters.recommendation) {
          data = data.filter(s => s.recommendation === filters.recommendation);
        }
      } else {
        const params: Record<string, string | number | boolean> = {
          limit: 100,
          sort_by: filters.sortBy,
          sort_desc: true,
        };
        if (filters.recommendation) params.recommendation = filters.recommendation;
        data = await api.getStocks(params);
      }
      
      setStocks(data);
    } catch (error) {
      console.error('Failed to load stocks:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadStockDetail = async (ticker: string) => {
    setLoading(true);
    setReport(null);
    try {
      const data = await api.getStock(ticker);
      setStockDetail(data);
      setView('detail');
    } catch (error) {
      console.error('Failed to load stock detail:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadReport = async (ticker: string, regenerate = false) => {
    setReportLoading(true);
    try {
      const data = await api.getStockReport(ticker, regenerate);
      setReport(data);
    } catch (error) {
      console.error('Failed to load report:', error);
    } finally {
      setReportLoading(false);
    }
  };

  const handleSearch = () => {
    if (searchTicker.trim()) {
      setSelectedTicker(searchTicker.trim().toUpperCase());
    }
  };

    const getRecommendationColor = (rec?: string) => {
      switch (rec) {
        case 'High Conviction Buy': return 'bg-green-600';
        case 'Speculative Buy': return 'bg-green-500';
        case 'Hold': return 'bg-yellow-500';
        case 'Avoid': return 'bg-orange-500';
        case 'Short Thesis': return 'bg-red-600';
        default: return 'bg-gray-500';
      }
    };

    // Helper to safely convert string/number values from API to number
    const toNumber = (value: number | string | null | undefined): number | null => {
      if (value === null || value === undefined) return null;
      const n = typeof value === 'number' ? value : Number(value);
      return Number.isFinite(n) ? n : null;
    };

    const formatPercent = (value?: number | string | null) => {
      const n = toNumber(value);
      if (n === null) return 'N/A';
      return `${(n * 100).toFixed(1)}%`;
    };

    const formatNumber = (value?: number | string | null) => {
      const n = toNumber(value);
      if (n === null) return 'N/A';
      if (n >= 1e12) return `$${(n / 1e12).toFixed(2)}T`;
      if (n >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
      if (n >= 1e6) return `$${(n / 1e6).toFixed(2)}M`;
      return `$${n.toFixed(2)}`;
    };

    const formatPrice = (value?: number | string | null) => {
      const n = toNumber(value);
      if (n === null) return 'N/A';
      return `$${n.toFixed(2)}`;
    };

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b border-gray-200 bg-white shadow-sm">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Target className="h-8 w-8 text-green-600" />
              <div>
                <h1 className="text-xl font-bold text-gray-900">Asymmetric Stock Analyzer</h1>
                <p className="text-sm text-gray-500">ARK-style investment analysis</p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Input
                  placeholder="Search ticker..."
                  value={searchTicker}
                  onChange={(e) => setSearchTicker(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                  className="w-40 bg-white border-gray-300"
                />
                <Button variant="outline" size="icon" onClick={handleSearch}>
                  <Search className="h-4 w-4" />
                </Button>
              </div>
              <nav className="flex gap-2">
                <Button
                  variant={view === 'dashboard' ? 'default' : 'ghost'}
                  onClick={() => { setView('dashboard'); setSelectedTicker(null); }}
                >
                  Dashboard
                </Button>
                <Button
                  variant={view === 'screener' ? 'default' : 'ghost'}
                  onClick={() => { setView('screener'); setSelectedTicker(null); }}
                >
                  Screener
                </Button>
              </nav>
            </div>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-6">
        {view === 'dashboard' && (
          <Dashboard
            stats={stats}
            stocks={stocks}
            loading={loading}
            onSelectStock={(ticker) => setSelectedTicker(ticker)}
            getRecommendationColor={getRecommendationColor}
            formatPercent={formatPercent}
            formatNumber={formatNumber}
          />
        )}

        {view === 'screener' && (
          <Screener
            stocks={stocks}
            loading={loading}
            filters={filters}
            setFilters={setFilters}
            onFilter={loadStocks}
            onSelectStock={(ticker) => setSelectedTicker(ticker)}
            getRecommendationColor={getRecommendationColor}
            formatPercent={formatPercent}
            formatNumber={formatNumber}
          />
        )}

        {view === 'detail' && stockDetail && (
          <StockDetail
            stock={stockDetail}
            report={report}
            reportLoading={reportLoading}
            onBack={() => { setView('screener'); setSelectedTicker(null); setStockDetail(null); }}
            onLoadReport={(regenerate) => loadReport(stockDetail.ticker, regenerate)}
            getRecommendationColor={getRecommendationColor}
            formatPercent={formatPercent}
            formatNumber={formatNumber}
            formatPrice={formatPrice}
          />
        )}
      </main>
    </div>
  );
}

interface DashboardProps {
  stats: Stats | null;
  stocks: Company[];
  loading: boolean;
  onSelectStock: (ticker: string) => void;
  getRecommendationColor: (rec?: string) => string;
  formatPercent: (value?: number) => string;
  formatNumber: (value?: number) => string;
}

function Dashboard({ stats, stocks, loading, onSelectStock, getRecommendationColor, formatPercent }: DashboardProps) {
  const topPicks = stocks.filter(s => s.recommendation === 'High Conviction Buy' || s.recommendation === 'Speculative Buy').slice(0, 10);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader className="pb-2">
            <CardDescription>Total Stocks</CardDescription>
            <CardTitle className="text-3xl text-gray-900">{stats?.total_stocks || 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader className="pb-2">
            <CardDescription>Analyzed</CardDescription>
            <CardTitle className="text-3xl text-gray-900">{stats?.analyzed_stocks || 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader className="pb-2">
            <CardDescription>High Conviction Buys</CardDescription>
            <CardTitle className="text-3xl text-green-600">
              {stats?.recommendation_counts?.['High Conviction Buy'] || 0}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader className="pb-2">
            <CardDescription>Short Thesis</CardDescription>
            <CardTitle className="text-3xl text-red-600">
              {stats?.recommendation_counts?.['Short Thesis'] || 0}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card className="bg-white border-gray-200 shadow-sm">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-green-500" />
            Top Asymmetric Opportunities
          </CardTitle>
          <CardDescription>Stocks with the highest risk/reward asymmetry</CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-2">
              {[...Array(5)].map((_, i) => (
                <Skeleton key={i} className="h-12 w-full bg-gray-100" />
              ))}
            </div>
          ) : topPicks.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow className="border-gray-200">
                  <TableHead>Ticker</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Platform</TableHead>
                  <TableHead>Expected CAGR</TableHead>
                  <TableHead>Asymmetry</TableHead>
                  <TableHead>Recommendation</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {topPicks.map((stock) => (
                  <TableRow
                    key={stock.ticker}
                    className="border-gray-200 cursor-pointer hover:bg-gray-100"
                    onClick={() => onSelectStock(stock.ticker)}
                  >
                    <TableCell className="font-mono font-bold">{stock.ticker}</TableCell>
                    <TableCell>{stock.name}</TableCell>
                    <TableCell>
                      <div className="flex gap-1 flex-wrap">
                        {stock.platform_tags?.slice(0, 2).map((tag) => (
                          <Badge key={tag} variant="outline" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell className="text-green-400">{formatPercent(stock.expected_5yr_cagr)}</TableCell>
                              <TableCell>{stock.asymmetry_ratio != null ? `${Number(stock.asymmetry_ratio).toFixed(2)}x` : 'N/A'}</TableCell>
                              <TableCell>
                                <Badge className={getRecommendationColor(stock.recommendation)}>
                                  {stock.recommendation}
                                </Badge>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    ) : (
                      <div className="text-center py-8 text-gray-500">
                        <p>No stocks analyzed yet.</p>
                        <p className="text-sm mt-2">Configure your FMP API key and refresh the universe to get started.</p>
            </div>
          )}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader>
            <CardTitle>Recommendation Distribution</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {['High Conviction Buy', 'Speculative Buy', 'Hold', 'Avoid', 'Short Thesis'].map((rec) => {
              const count = stats?.recommendation_counts?.[rec] || 0;
              const total = stats?.analyzed_stocks || 1;
              const percent = (count / total) * 100;
              return (
                <div key={rec} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span>{rec}</span>
                    <span>{count}</span>
                  </div>
                  <Progress value={percent} className="h-2" />
                </div>
              );
            })}
          </CardContent>
        </Card>

        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader>
            <CardTitle>Innovation Platforms</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {['AI', 'Quantum', 'Robotics', 'Energy Storage', 'Genomics', 'Fintech', 'Semiconductor', 'Cloud', 'Autonomous Vehicles', 'Space'].map((platform) => (
                <Badge key={platform} variant="outline" className="cursor-pointer hover:bg-gray-100">
                  {platform}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

interface ScreenerProps {
  stocks: Company[];
  loading: boolean;
  filters: { platform: string; recommendation: string; sortBy: string };
  setFilters: (filters: { platform: string; recommendation: string; sortBy: string }) => void;
  onFilter: () => void;
  onSelectStock: (ticker: string) => void;
  getRecommendationColor: (rec?: string) => string;
  formatPercent: (value?: number) => string;
  formatNumber: (value?: number) => string;
}

function Screener({ stocks, loading, filters, setFilters, onFilter, onSelectStock, getRecommendationColor, formatPercent, formatNumber }: ScreenerProps) {
  return (
    <div className="space-y-4">
      <Card className="bg-white border-gray-200 shadow-sm">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-4">
            <Select
              value={filters.platform}
              onValueChange={(value) => setFilters({ ...filters, platform: value === 'all' ? '' : value })}
            >
              <SelectTrigger className="w-48 bg-gray-100 border-gray-300">
                <SelectValue placeholder="Platform" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Platforms</SelectItem>
                <SelectItem value="AI">AI</SelectItem>
                <SelectItem value="Quantum">Quantum</SelectItem>
                <SelectItem value="Robotics">Robotics</SelectItem>
                <SelectItem value="Energy Storage">Energy Storage</SelectItem>
                <SelectItem value="Genomics">Genomics</SelectItem>
                <SelectItem value="Fintech">Fintech</SelectItem>
                <SelectItem value="Semiconductor">Semiconductor</SelectItem>
                <SelectItem value="Cloud">Cloud</SelectItem>
                <SelectItem value="Autonomous Vehicles">Autonomous Vehicles</SelectItem>
                <SelectItem value="Space">Space</SelectItem>
              </SelectContent>
            </Select>

            <Select
              value={filters.recommendation}
              onValueChange={(value) => setFilters({ ...filters, recommendation: value === 'all' ? '' : value })}
            >
              <SelectTrigger className="w-48 bg-gray-100 border-gray-300">
                <SelectValue placeholder="Recommendation" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Recommendations</SelectItem>
                <SelectItem value="High Conviction Buy">High Conviction Buy</SelectItem>
                <SelectItem value="Speculative Buy">Speculative Buy</SelectItem>
                <SelectItem value="Hold">Hold</SelectItem>
                <SelectItem value="Avoid">Avoid</SelectItem>
                <SelectItem value="Short Thesis">Short Thesis</SelectItem>
              </SelectContent>
            </Select>

            <Select
              value={filters.sortBy}
              onValueChange={(value) => setFilters({ ...filters, sortBy: value })}
            >
              <SelectTrigger className="w-48 bg-gray-100 border-gray-300">
                <SelectValue placeholder="Sort by" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="overall_score">Overall Score</SelectItem>
                <SelectItem value="expected_5yr_cagr">Expected CAGR</SelectItem>
                <SelectItem value="asymmetry_ratio">Asymmetry Ratio</SelectItem>
                <SelectItem value="market_cap">Market Cap</SelectItem>
              </SelectContent>
            </Select>

            <Button onClick={onFilter} className="bg-green-600 hover:bg-green-700">
              Apply Filters
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-white border-gray-200 shadow-sm">
        <CardHeader>
          <CardTitle>Stock Screener</CardTitle>
          <CardDescription>{stocks.length} stocks found</CardDescription>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="space-y-2">
              {[...Array(10)].map((_, i) => (
                <Skeleton key={i} className="h-12 w-full bg-gray-100" />
              ))}
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="border-gray-200">
                  <TableHead>Ticker</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Sector</TableHead>
                  <TableHead>Market Cap</TableHead>
                  <TableHead>Score</TableHead>
                  <TableHead>Expected CAGR</TableHead>
                  <TableHead>Asymmetry</TableHead>
                  <TableHead>Recommendation</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {stocks.map((stock) => (
                  <TableRow
                    key={stock.ticker}
                    className="border-gray-200 cursor-pointer hover:bg-gray-100"
                    onClick={() => onSelectStock(stock.ticker)}
                  >
                    <TableCell className="font-mono font-bold">{stock.ticker}</TableCell>
                    <TableCell className="max-w-48 truncate">{stock.name}</TableCell>
                    <TableCell>{stock.sector}</TableCell>
                    <TableCell>{formatNumber(stock.market_cap)}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Progress value={stock.overall_score || 0} className="w-16 h-2" />
                        <span className="text-sm">{stock.overall_score || 0}</span>
                      </div>
                    </TableCell>
                    <TableCell className={stock.expected_5yr_cagr && stock.expected_5yr_cagr > 0 ? 'text-green-400' : 'text-red-400'}>
                      {formatPercent(stock.expected_5yr_cagr)}
                    </TableCell>
                    <TableCell>{stock.asymmetry_ratio != null ? `${Number(stock.asymmetry_ratio).toFixed(2)}x` : 'N/A'}</TableCell>
                    <TableCell>
                      <Badge className={getRecommendationColor(stock.recommendation)}>
                        {stock.recommendation || 'Not Analyzed'}
                      </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

interface StockDetailProps {
  stock: CompanyDetail;
  report: LLMReport | null;
  reportLoading: boolean;
  onBack: () => void;
  onLoadReport: (regenerate: boolean) => void;
  getRecommendationColor: (rec?: string) => string;
  formatPercent: (value?: number) => string;
  formatNumber: (value?: number) => string;
  formatPrice: (value?: number) => string;
}

function StockDetail({ stock, report, reportLoading, onBack, onLoadReport, getRecommendationColor, formatPercent, formatNumber, formatPrice }: StockDetailProps) {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={onBack}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back
        </Button>
      </div>

      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-3xl font-bold">{stock.ticker}</h1>
            <Badge className={getRecommendationColor(stock.recommendation)}>
              {stock.recommendation || 'Not Analyzed'}
            </Badge>
          </div>
          <p className="text-xl text-gray-600">{stock.name}</p>
          <p className="text-sm text-gray-500">{stock.sector} | {stock.industry}</p>
        </div>
        <div className="text-right">
          <p className="text-3xl font-bold">{formatPrice(stock.current_price)}</p>
          <p className="text-gray-600">{formatNumber(stock.market_cap)} Market Cap</p>
        </div>
      </div>

      <div className="flex gap-2 flex-wrap">
        {stock.platform_tags?.map((tag) => (
          <Badge key={tag} variant="outline">
            {tag}
          </Badge>
        ))}
      </div>

      <Tabs defaultValue="scores" className="w-full">
        <TabsList className="bg-gray-100">
          <TabsTrigger value="scores">Analysis Scores</TabsTrigger>
          <TabsTrigger value="scenarios">Scenario Analysis</TabsTrigger>
          <TabsTrigger value="calculations">Calculation Details</TabsTrigger>
          <TabsTrigger value="report">Full Report</TabsTrigger>
        </TabsList>

        <TabsContent value="scores" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <ScoreCard
              title="Technology Platform"
              score={stock.technology_platform_score}
              icon={<Zap className="h-5 w-5 text-purple-500" />}
            />
            <ScoreCard
              title="Moat Strength"
              score={stock.moat_score}
              label={stock.moat_trend}
              icon={<Shield className="h-5 w-5 text-blue-500" />}
            />
            <ScoreCard
              title="Unit Economics"
              score={stock.unit_economics_score}
              label={stock.unit_economics_label}
              icon={<DollarSign className="h-5 w-5 text-green-500" />}
            />
            <ScoreCard
              title="Leverage Risk"
              score={stock.leverage_risk_score}
              label={stock.leverage_label}
              icon={<BarChart3 className="h-5 w-5 text-orange-500" />}
            />
            <ScoreCard
              title="Asymmetry"
              score={stock.asymmetry_score}
              icon={<Target className="h-5 w-5 text-green-500" />}
            />
          </div>

          <Card className="bg-white border-gray-200 shadow-sm">
            <CardHeader>
              <CardTitle>Overall Score</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center gap-4">
                <div className="text-5xl font-bold">{stock.overall_score || 0}</div>
                <Progress value={stock.overall_score || 0} className="flex-1 h-4" />
              </div>
              {stock.recommendation_reason && (
                <p className="mt-4 text-gray-600">{stock.recommendation_reason}</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="scenarios" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="bg-white border-gray-200 shadow-sm border-l-4 border-l-red-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingDown className="h-5 w-5 text-red-500" />
                  Bear Case (25%)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-red-400">{formatPrice(stock.bear_fair_value)}</p>
                <p className="text-sm text-gray-600">Fair Value</p>
              </CardContent>
            </Card>

            <Card className="bg-white border-gray-200 shadow-sm border-l-4 border-l-yellow-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-5 w-5 text-yellow-500" />
                  Base Case (50%)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-yellow-400">{formatPrice(stock.base_fair_value)}</p>
                <p className="text-sm text-gray-600">Fair Value</p>
              </CardContent>
            </Card>

            <Card className="bg-white border-gray-200 shadow-sm border-l-4 border-l-green-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-green-500" />
                  Bull Case (25%)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-3xl font-bold text-green-400">{formatPrice(stock.bull_fair_value)}</p>
                <p className="text-sm text-gray-600">Fair Value</p>
              </CardContent>
            </Card>
          </div>

          <Card className="bg-white border-gray-200 shadow-sm">
            <CardHeader>
              <CardTitle>Expected Value Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                <div>
                  <p className="text-sm text-gray-600">Expected Value</p>
                  <p className="text-2xl font-bold">{formatPrice(stock.expected_value)}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Expected 5yr CAGR</p>
                  <p className={`text-2xl font-bold ${stock.expected_5yr_cagr && stock.expected_5yr_cagr > 0 ? 'text-green-400' : 'text-red-400'}`}>
                    {formatPercent(stock.expected_5yr_cagr)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Upside Potential</p>
                  <p className="text-2xl font-bold text-green-400">{formatPercent(stock.upside_pct)}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600">Downside Risk</p>
                  <p className="text-2xl font-bold text-red-400">{formatPercent(stock.downside_pct)}</p>
                </div>
              </div>
              <div className="mt-6 p-4 bg-gray-100 rounded-lg">
                <p className="text-sm text-gray-600">Asymmetry Ratio</p>
                                <p className="text-4xl font-bold">{stock.asymmetry_ratio != null ? `${Number(stock.asymmetry_ratio).toFixed(2)}x` : 'N/A'}</p>
                                <p className="text-sm text-gray-500 mt-1">
                                  {stock.asymmetry_ratio && Number(stock.asymmetry_ratio) > 2
                    ? 'Highly asymmetric - upside significantly exceeds downside'
                                        : stock.asymmetry_ratio && Number(stock.asymmetry_ratio) > 1
                                        ? 'Moderately asymmetric - favorable risk/reward'
                    : 'Low asymmetry - limited upside vs downside'}
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="calculations" className="space-y-4">
          {stock.calculation_details ? (
            <>
              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>Valuation Methodology</CardTitle>
                  <CardDescription>
                    Revenue-multiple (P/S) approach for high-growth disruptive tech companies
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                    <p className="font-mono text-sm text-blue-800">
                      {stock.calculation_details.formula || '5yr Price Target = Revenue × (1 + Growth)^5 × P/S Multiple ÷ Shares'}
                    </p>
                  </div>
                  <p className="mt-4 text-sm text-gray-600">
                    This methodology is appropriate for high-growth companies that may not yet be profitable. 
                    Instead of discounting future earnings (DCF), we project revenue growth and apply 
                    industry-appropriate revenue multiples (Price-to-Sales) to estimate 5-year price targets.
                  </p>
                </CardContent>
              </Card>

              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>Input Data (from FMP)</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                    <div>
                      <p className="text-sm text-gray-600">Current Revenue (TTM)</p>
                      <p className="text-xl font-bold">{formatNumber(stock.calculation_details.revenue)}</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Shares Outstanding</p>
                      <p className="text-xl font-bold">
                        {stock.calculation_details.shares_outstanding 
                          ? `${(Number(stock.calculation_details.shares_outstanding) / 1e9).toFixed(2)}B`
                          : 'N/A'}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Historical Revenue Growth</p>
                      <p className="text-xl font-bold">{formatPercent(stock.calculation_details.historical_growth)}</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Current Price</p>
                      <p className="text-xl font-bold">{formatPrice(stock.calculation_details.current_price)}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>S-Curve Adoption Stage</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center gap-4">
                    <Badge className={
                      stock.calculation_details.adoption_stage === 'early' ? 'bg-green-500' :
                      stock.calculation_details.adoption_stage === 'mid' ? 'bg-yellow-500' :
                      'bg-gray-500'
                    }>
                      {stock.calculation_details.adoption_stage?.toUpperCase() || 'N/A'} STAGE
                    </Badge>
                    <p className="text-sm text-gray-600">
                      {stock.calculation_details.adoption_stage === 'early' 
                        ? 'Small revenue (<$1B) with high growth (>30%) - can sustain 25-50% growth'
                        : stock.calculation_details.adoption_stage === 'mid'
                        ? 'Medium revenue (<$10B) with moderate growth (>15%) - expect 15-30% growth'
                        : 'Large revenue or low growth - expect mature 5-15% growth'}
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>Revenue Multiple (P/S) Assumptions</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
                    <div>
                      <p className="text-sm text-gray-600">Sector Base Multiple</p>
                      <p className="text-xl font-bold">{Number(stock.calculation_details.sector_revenue_multiple || 0).toFixed(1)}x</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Quality Boost</p>
                      <p className="text-xl font-bold">{Number(stock.calculation_details.quality_boost || 1).toFixed(1)}x</p>
                      <p className="text-xs text-gray-500">Based on unit economics + platform scores</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Adjusted Base Multiple</p>
                      <p className="text-xl font-bold">{Number(stock.calculation_details.adjusted_base_multiple || 0).toFixed(1)}x</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>Scenario Assumptions</CardTitle>
                </CardHeader>
                <CardContent>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Scenario</TableHead>
                        <TableHead>Probability</TableHead>
                        <TableHead>Revenue CAGR</TableHead>
                        <TableHead>P/S Multiple</TableHead>
                        <TableHead>5yr Projected Revenue</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      <TableRow className="bg-red-50">
                        <TableCell className="font-medium text-red-600">Bear Case</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.bear_probability)}</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.bear_growth)}</TableCell>
                        <TableCell>{Number(stock.calculation_details.bear_multiple || 0).toFixed(1)}x</TableCell>
                        <TableCell>{formatNumber(stock.calculation_details.bear_projected_revenue)}</TableCell>
                      </TableRow>
                      <TableRow className="bg-yellow-50">
                        <TableCell className="font-medium text-yellow-600">Base Case</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.base_probability)}</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.base_growth)}</TableCell>
                        <TableCell>{Number(stock.calculation_details.base_multiple || 0).toFixed(1)}x</TableCell>
                        <TableCell>{formatNumber(stock.calculation_details.base_projected_revenue)}</TableCell>
                      </TableRow>
                      <TableRow className="bg-green-50">
                        <TableCell className="font-medium text-green-600">Bull Case</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.bull_probability)}</TableCell>
                        <TableCell>{formatPercent(stock.calculation_details.bull_growth)}</TableCell>
                        <TableCell>{Number(stock.calculation_details.bull_multiple || 0).toFixed(1)}x</TableCell>
                        <TableCell>{formatNumber(stock.calculation_details.bull_projected_revenue)}</TableCell>
                      </TableRow>
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>

              <Card className="bg-white border-gray-200 shadow-sm">
                <CardHeader>
                  <CardTitle>Price Target Calculation</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <div className="p-4 bg-red-50 rounded-lg border border-red-200">
                        <p className="text-sm text-red-600 font-medium">Bear Case Price Target</p>
                        <p className="text-2xl font-bold text-red-700">{formatPrice(stock.bear_fair_value)}</p>
                        <p className="text-xs text-red-500 mt-1">
                          = {formatNumber(stock.calculation_details.bear_projected_revenue)} × {Number(stock.calculation_details.bear_multiple || 0).toFixed(1)}x ÷ {(Number(stock.calculation_details.shares_outstanding || 0) / 1e9).toFixed(2)}B shares
                        </p>
                      </div>
                      <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                        <p className="text-sm text-yellow-600 font-medium">Base Case Price Target</p>
                        <p className="text-2xl font-bold text-yellow-700">{formatPrice(stock.base_fair_value)}</p>
                        <p className="text-xs text-yellow-500 mt-1">
                          = {formatNumber(stock.calculation_details.base_projected_revenue)} × {Number(stock.calculation_details.base_multiple || 0).toFixed(1)}x ÷ {(Number(stock.calculation_details.shares_outstanding || 0) / 1e9).toFixed(2)}B shares
                        </p>
                      </div>
                      <div className="p-4 bg-green-50 rounded-lg border border-green-200">
                        <p className="text-sm text-green-600 font-medium">Bull Case Price Target</p>
                        <p className="text-2xl font-bold text-green-700">{formatPrice(stock.bull_fair_value)}</p>
                        <p className="text-xs text-green-500 mt-1">
                          = {formatNumber(stock.calculation_details.bull_projected_revenue)} × {Number(stock.calculation_details.bull_multiple || 0).toFixed(1)}x ÷ {(Number(stock.calculation_details.shares_outstanding || 0) / 1e9).toFixed(2)}B shares
                        </p>
                      </div>
                    </div>
                    <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                      <p className="text-sm text-blue-600 font-medium">Expected Value Calculation</p>
                      <p className="text-2xl font-bold text-blue-700">{formatPrice(stock.expected_value)}</p>
                      <p className="text-xs text-blue-500 mt-1">
                        = ({formatPercent(stock.calculation_details.bear_probability)} × {formatPrice(stock.bear_fair_value)}) + ({formatPercent(stock.calculation_details.base_probability)} × {formatPrice(stock.base_fair_value)}) + ({formatPercent(stock.calculation_details.bull_probability)} × {formatPrice(stock.bull_fair_value)})
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </>
          ) : (
            <Card className="bg-white border-gray-200 shadow-sm">
              <CardContent className="py-8 text-center text-gray-500">
                <p>Calculation details not available for this stock.</p>
                <p className="text-sm mt-2">This may be because the stock hasn't been fully analyzed yet.</p>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="report" className="space-y-4">
          <Card className="bg-white border-gray-200 shadow-sm">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>ARK-Style Investment Report</CardTitle>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    onClick={() => onLoadReport(false)}
                    disabled={reportLoading}
                  >
                    {reportLoading ? (
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                    ) : null}
                    Load Report
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => onLoadReport(true)}
                    disabled={reportLoading}
                  >
                    Regenerate
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {reportLoading ? (
                <div className="space-y-4">
                  <Skeleton className="h-4 w-full bg-gray-100" />
                  <Skeleton className="h-4 w-3/4 bg-gray-100" />
                  <Skeleton className="h-4 w-5/6 bg-gray-100" />
                  <Skeleton className="h-32 w-full bg-gray-100" />
                </div>
              ) : report?.report_markdown ? (
                <div className="prose max-w-none">
                  <pre className="whitespace-pre-wrap text-sm bg-gray-100 p-4 rounded-lg overflow-auto">
                    {report.report_markdown}
                  </pre>
                  {report.generated_at && (
                    <p className="text-xs text-gray-500 mt-4">
                      Generated: {new Date(report.generated_at).toLocaleString()} | Model: {report.model_used}
                    </p>
                  )}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <p>No report generated yet.</p>
                  <p className="text-sm mt-2">Click "Load Report" to generate an ARK-style investment analysis.</p>
                  <p className="text-xs mt-1 text-gray-600">Requires OpenAI API key to be configured.</p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {stock.description && (
        <Card className="bg-white border-gray-200 shadow-sm">
          <CardHeader>
            <CardTitle>Company Description</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-gray-300">{stock.description}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

interface ScoreCardProps {
  title: string;
  score?: number;
  label?: string;
  icon: React.ReactNode;
}

function ScoreCard({ title, score, label, icon }: ScoreCardProps) {
  return (
    <Card className="bg-white border-gray-200 shadow-sm">
      <CardHeader className="pb-2">
        <CardDescription className="flex items-center gap-2">
          {icon}
          {title}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="flex items-end gap-2">
          <span className="text-3xl font-bold">{score ?? 'N/A'}</span>
          <span className="text-sm text-gray-600">/100</span>
        </div>
        {label && (
          <Badge variant="outline" className="mt-2">
            {label}
          </Badge>
        )}
        <Progress value={score || 0} className="mt-2 h-2" />
      </CardContent>
    </Card>
  );
}

export default App
