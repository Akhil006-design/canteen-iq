import React from 'react';
import { Link } from 'react-router-dom';
import {
  TrendingUp, ChefHat, Boxes, Trash2, BarChart3, Lightbulb,
  Sliders, FileText, ArrowRight, CheckCircle2, Leaf, ShieldCheck,
  ChevronRight
} from 'lucide-react';

const features = [
  { icon: TrendingUp, title: 'AI Demand Forecasting', desc: 'Compares baseline moving averages with Random Forest & Gradient Boosting on held-out dates.' },
  { icon: ChefHat, title: 'Smart Food Preparation', desc: 'Turn next-day predictions into actionable kitchen prep quantities with configurable safety buffers.' },
  { icon: Boxes, title: 'Inventory Intelligence', desc: 'Track stock thresholds, low-stock alerts, suppliers, and automatic recipe-linked consumption.' },
  { icon: Trash2, title: 'Food Waste Analytics', desc: 'Distinguish leftover from discarded food, quantify monetary loss, and spot overprepared items.' },
  { icon: BarChart3, title: 'Sales & Revenue Analytics', desc: 'Real-time KPIs, category contribution, peak-hour distribution, and payment breakdowns.' },
  { icon: Lightbulb, title: 'Operational Insights', desc: 'Automated alerts generated directly from your database—never fabricated statistics.' },
  { icon: Sliders, title: 'What-If Simulator', desc: 'Test demand swings, price changes, and safety buffers safely without modifying live records.' },
  { icon: FileText, title: 'Automated Reports', desc: 'Export filtered operational, waste, inventory, and forecast reports to CSV and PDF.' },
];

const steps = [
  { num: '01', title: 'Collect operational data', desc: 'Record daily sales, menu recipes, preparation batches, and leftover food or upload CSVs.' },
  { num: '02', title: 'Analyze consumption', desc: 'Aggregate weekday demand patterns, peak service hours, and category-level revenue.' },
  { num: '03', title: 'Generate forecasts', desc: 'Evaluate ML models chronologically using MAE, RMSE, and safe MAPE metrics.' },
  { num: '04', title: 'Serve smarter', desc: 'Align kitchen prep, replenish low-stock ingredients early, and cut avoidable food waste.' },
];

const faqs = [
  { q: 'What is CanteenIQ?', a: 'CanteenIQ is an AI-powered food service intelligence platform built for colleges, universities, and institutional cafeterias to forecast demand, optimize preparation, manage inventory, and reduce food waste.' },
  { q: 'How does demand forecasting work?', a: 'It builds lag, rolling average, and weekday features from your sales history, evaluates baseline vs. Random Forest and Gradient Boosting models on a held-out chronological split, and recommends prep quantities.' },
  { q: 'Can small college canteens use it?', a: 'Yes. It runs cleanly with a lightweight SQLite database for small setups and scales to PostgreSQL for larger institutions.' },
  { q: 'Does it require historical data to start?', a: 'No. CanteenIQ ships with a clearly labeled 90-day synthetic Indian college canteen DEMO dataset so you can explore every feature immediately.' },
  { q: 'Can students access admin dashboards?', a: 'No. Strict JWT role-based access control restricts students to the public read-only daily menu and availability view.' },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-ivory text-charcoal">
      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-border bg-ivory/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-forest text-white">
              <Leaf className="h-5 w-5" />
            </div>
            <span className="font-display text-xl font-bold tracking-tight text-forest">CanteenIQ</span>
          </Link>
          <nav className="hidden items-center gap-8 text-sm font-medium text-charcoal/80 md:flex">
            <a href="#problem" className="hover:text-forest transition">Product</a>
            <a href="#features" className="hover:text-forest transition">Features</a>
            <a href="#how-it-works" className="hover:text-forest transition">How It Works</a>
            <a href="#faq" className="hover:text-forest transition">FAQ</a>
            <Link to="/student" className="hover:text-forest transition">Student Menu</Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link to="/auth" className="text-sm font-medium text-charcoal hover:text-forest px-3 py-2">Sign In</Link>
            <Link to="/auth?mode=register" className="btn-primary">Get Started</Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-6 pt-16 pb-20 lg:pt-24">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-mint px-3.5 py-1 text-xs font-semibold text-forest mb-6">
              <ShieldCheck className="h-3.5 w-3.5 text-primary" />
              AI-Powered Food Service Intelligence
            </div>
            <h1 className="font-display text-4xl font-extrabold leading-[1.12] tracking-tight text-forest sm:text-5xl lg:text-6xl">
              Smarter Canteens. Less Waste. Better Decisions.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-muted">
              Turn everyday canteen operations into intelligent decisions with AI-powered demand forecasting, inventory insights, and food waste analytics.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/auth" className="btn-primary px-6 py-3 text-base">
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#features" className="btn-secondary px-6 py-3 text-base">
                Explore Features
              </a>
            </div>
            <p className="mt-5 text-xs text-muted">
              Predict Demand. Reduce Waste. Serve Smarter. • Includes 90-day DEMO dataset.
            </p>
          </div>

          <div className="relative">
            <div className="card-surface overflow-hidden p-5">
              <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-muted">Command Center Preview</p>
                  <p className="font-display text-base font-bold text-forest">National Institute Demo Canteen</p>
                </div>
                <span className="rounded-md bg-mint px-2.5 py-1 text-xs font-semibold text-primary">DEMO DATA</span>
              </div>
              <div className="grid grid-cols-2 gap-3 mb-4">
                <div className="rounded-lg bg-ivory p-3.5 border border-border">
                  <p className="text-xs text-muted">Forecasted Demand</p>
                  <p className="mt-1 font-display text-xl font-bold text-forest">Next-Day ML</p>
                  <p className="mt-0.5 text-xs text-primary">Random Forest / GB</p>
                </div>
                <div className="rounded-lg bg-ivory p-3.5 border border-border">
                  <p className="text-xs text-muted">Inventory Alerts</p>
                  <p className="mt-1 font-display text-xl font-bold text-forest">Live Tracking</p>
                  <p className="mt-0.5 text-xs text-gold font-medium">Auto-deducted recipes</p>
                </div>
              </div>
              <div className="rounded-lg border border-border bg-forest p-5 text-white">
                <p className="text-xs uppercase tracking-wider text-white/70">Smart Preparation Engine</p>
                <p className="mt-1 text-sm leading-relaxed text-white/95">
                  Compare actual sold quantities against ML demand forecasts, apply a configurable safety buffer, and eliminate avoidable end-of-day leftovers.
                </p>
                <div className="mt-4 flex items-center gap-2 text-xs font-medium text-gold">
                  <CheckCircle2 className="h-4 w-4" /> Real backend API & SQLite/PostgreSQL storage
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Problem vs Solution */}
      <section id="problem" className="border-y border-border bg-white py-20">
        <div className="mx-auto max-w-7xl px-6">
          <div className="max-w-2xl">
            <h2 className="font-display text-3xl font-bold text-forest">From guesswork to data-driven operations</h2>
            <p className="mt-3 text-muted">Traditional canteens rely on manual estimation, leading to shortages during peak hours and costly leftovers.</p>
          </div>
          <div className="mt-10 grid gap-6 md:grid-cols-2">
            <div className="rounded-xl border border-border bg-ivory p-7">
              <p className="text-xs font-semibold uppercase tracking-wider text-muted mb-4">Traditional Canteen</p>
              <ul className="space-y-3 text-sm text-charcoal/85">
                {['Guess-based daily food preparation', 'Manual inventory tracking and surprise stockouts', 'Unpredictable shortages during peak lunch hours', 'Unmeasured leftover and discarded food waste'].map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <span className="mt-1 h-2 w-2 rounded-full bg-muted/60 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-xl border border-primary/30 bg-mint/50 p-7">
              <p className="text-xs font-semibold uppercase tracking-wider text-primary mb-4">CanteenIQ Platform</p>
              <ul className="space-y-3 text-sm font-medium text-forest">
                {['Data-driven ML demand forecasting per menu item', 'Intelligent stock monitoring with replenishment alerts', 'Actionable preparation recommendations with safety buffers', 'Detailed waste cost tracking and What-If scenario testing'].map((item) => (
                  <li key={item} className="flex items-start gap-3">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 text-primary shrink-0" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Core Features */}
      <section id="features" className="mx-auto max-w-7xl px-6 py-20">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="font-display text-3xl font-bold text-forest">Everything required to run an intelligent canteen</h2>
          <p className="mt-3 text-muted">Designed as a commercial-grade SaaS workspace for administrators, kitchen managers, and institutional leaders.</p>
        </div>
        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="card-surface p-6 transition hover:border-primary/40">
                <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-mint text-primary">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-display text-base font-bold text-forest">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y border-border bg-white py-20">
        <div className="mx-auto max-w-7xl px-6">
          <h2 className="font-display text-3xl font-bold text-forest">How It Works</h2>
          <div className="mt-10 grid gap-6 md:grid-cols-4">
            {steps.map((s) => (
              <div key={s.num} className="rounded-xl border border-border bg-ivory p-6">
                <span className="font-display text-2xl font-extrabold text-gold">{s.num}</span>
                <h3 className="mt-3 font-display text-base font-bold text-forest">{s.title}</h3>
                <p className="mt-2 text-sm text-muted">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="mx-auto max-w-4xl px-6 py-20">
        <h2 className="font-display text-3xl font-bold text-forest text-center">Frequently Asked Questions</h2>
        <div className="mt-10 space-y-4">
          {faqs.map((faq) => (
            <div key={faq.q} className="card-surface p-6">
              <h3 className="font-display text-base font-semibold text-forest flex items-center gap-2">
                <ChevronRight className="h-4 w-4 text-primary shrink-0" />
                {faq.q}
              </h3>
              <p className="mt-2 pl-6 text-sm leading-relaxed text-muted">{faq.a}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Final CTA */}
      <section className="mx-auto max-w-7xl px-6 pb-20">
        <div className="rounded-2xl bg-forest px-8 py-14 text-center text-white">
          <h2 className="font-display text-3xl font-bold sm:text-4xl">Make Every Meal Count.</h2>
          <p className="mx-auto mt-3 max-w-xl text-white/80">
            Explore the complete CanteenIQ dashboard using the built-in 90-day demo dataset or register your institution.
          </p>
          <div className="mt-8">
            <Link to="/auth" className="inline-flex items-center gap-2 rounded-lg bg-gold px-6 py-3 text-sm font-semibold text-forest transition hover:bg-gold/90">
              Start Managing Smarter <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border bg-white py-10">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-6 sm:flex-row">
          <div className="flex items-center gap-2">
            <Leaf className="h-5 w-5 text-primary" />
            <span className="font-display font-bold text-forest">CanteenIQ</span>
            <span className="text-xs text-muted ml-2">Predict Demand. Reduce Waste. Serve Smarter.</span>
          </div>
          <div className="flex items-center gap-6 text-xs text-muted">
            <Link to="/student" className="hover:text-forest">Student Menu</Link>
            <Link to="/auth" className="hover:text-forest">Sign In</Link>
            <a href="#features" className="hover:text-forest">Features</a>
            <a href="#faq" className="hover:text-forest">FAQ</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
