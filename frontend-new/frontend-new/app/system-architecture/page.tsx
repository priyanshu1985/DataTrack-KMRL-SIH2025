'use client'

import Link from 'next/link'
import LandingHeader from '@/components/landing/LandingHeader'
import LandingFooter from '@/components/landing/LandingFooter'
import { 
  Monitor,
  Server,
  Database,
  Shield,
  Cpu,
  Globe,
  Cloud,
  Layers,
  Lock,
  Users,
  FileText,
  Zap,
  Activity,
  Download,
  Maximize2,
  Building2
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useLanguage } from '@/contexts/language-context'

export default function SystemArchitecturePage() {
  const { t } = useLanguage()

  return (
    <div className="min-h-screen bg-background">
      <LandingHeader />
      
      <main>
        {/* Hero Section */}
        <section className="pt-20 pb-8 md:pt-28 md:pb-12 bg-background">
          <div className="section-container">
            <div className="max-w-3xl">
              {/* Badge */}
              <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-muted border border-border rounded text-sm text-muted-foreground mb-6">
                <Building2 className="w-4 h-4" />
                <span>Technical Documentation</span>
              </div>

              {/* Title */}
              <h1 className="text-3xl md:text-4xl lg:text-5xl font-semibold text-foreground leading-tight mb-4">
                System Architecture
                <span className="block text-xl md:text-2xl lg:text-3xl font-normal text-muted-foreground mt-2">
                  Enterprise-grade document management infrastructure
                </span>
              </h1>

              {/* Subtitle */}
              <p className="text-lg text-muted-foreground mb-8">
                A comprehensive overview of DataTrack's technical architecture, 
                designed for scalability, security, and reliability.
              </p>
            </div>
          </div>
        </section>

        {/* Architecture Diagram */}
        <section className="py-10 md:py-12 bg-muted/30">
          <div className="section-container">

            <div className="govt-card max-w-6xl mx-auto">
              <div className="aspect-[16/10] relative bg-muted/50 rounded-lg overflow-hidden">
                <img
                  src="/images/system-architecture.png"
                  alt="DataTrack System Architecture Diagram"
                  className="w-full h-full object-contain"
                />
              </div>
              
              {/* Action Buttons */}
              <div className="flex flex-wrap items-center gap-3 mt-6 pt-6 border-t border-border">
                <Button variant="govt" asChild>
                  <a href="/images/system-architecture.png" download="DataTrack-Architecture.png">
                    <Download className="w-4 h-4 mr-2" />
                    Download Diagram
                  </a>
                </Button>
                <Button variant="govt-outline" asChild>
                  <a href="/images/system-architecture.png" target="_blank" rel="noopener noreferrer">
                    <Maximize2 className="w-4 h-4 mr-2" />
                    View Full Size
                  </a>
                </Button>
              </div>
            </div>
          </div>
        </section>

        {/* Core Components */}
        <section className="py-10 md:py-12 bg-background">
          <div className="section-container">
            <div className="max-w-3xl mb-6">
              <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
                Core Components
              </h2>
              <p className="text-muted-foreground">
                Key architectural layers that power the DataTrack system.
              </p>
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              {/* Frontend Layer */}
              <div className="govt-card">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center justify-center w-12 h-12 bg-primary/10 rounded">
                    <Monitor className="w-6 h-6 text-primary" />
                  </div>
                  <span className="text-xs font-medium text-muted-foreground bg-muted border border-border px-2 py-1 rounded">
                    Next.js 14
                  </span>
                </div>
                <h3 className="text-lg font-medium text-foreground mb-2">
                  Frontend Layer
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  Modern web application with server-side rendering and progressive web app capabilities.
                </p>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li className="flex items-start gap-2">
                    <Globe className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Next.js-based responsive interface</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Monitor className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Mobile PWA for offline access</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Cloud className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>API Gateway for secure routing</span>
                  </li>
                </ul>
              </div>

              {/* Backend Services */}
              <div className="govt-card">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center justify-center w-12 h-12 bg-secondary/10 rounded">
                    <Server className="w-6 h-6 text-secondary" />
                  </div>
                  <span className="text-xs font-medium text-muted-foreground bg-muted border border-border px-2 py-1 rounded">
                    FastAPI
                  </span>
                </div>
                <h3 className="text-lg font-medium text-foreground mb-2">
                  Backend Services
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  High-performance microservices architecture for scalable document processing.
                </p>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li className="flex items-start gap-2">
                    <Activity className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Real-time analytics service</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Zap className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Multi-channel notification system</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Globe className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Hybrid semantic search engine</span>
                  </li>
                </ul>
              </div>

              {/* AI & Processing */}
              <div className="govt-card">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center justify-center w-12 h-12 bg-accent/10 rounded">
                    <Cpu className="w-6 h-6 text-accent" />
                  </div>
                  <span className="text-xs font-medium text-muted-foreground bg-muted border border-border px-2 py-1 rounded">
                    AI-Powered
                  </span>
                </div>
                <h3 className="text-lg font-medium text-foreground mb-2">
                  AI & Document Processing
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  Advanced AI capabilities for intelligent document analysis and classification.
                </p>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li className="flex items-start gap-2">
                    <FileText className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Google Vision OCR for text extraction</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Cpu className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Ollama/Gemini for classification</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Layers className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Redis queue for async processing</span>
                  </li>
                </ul>
              </div>

              {/* Data Storage */}
              <div className="govt-card">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center justify-center w-12 h-12 bg-[hsl(var(--success))]/10 rounded">
                    <Database className="w-6 h-6 text-[hsl(var(--success))]" />
                  </div>
                  <span className="text-xs font-medium text-muted-foreground bg-muted border border-border px-2 py-1 rounded">
                    PostgreSQL
                  </span>
                </div>
                <h3 className="text-lg font-medium text-foreground mb-2">
                  Data Storage Layer
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  Distributed storage infrastructure for scalable document management.
                </p>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li className="flex items-start gap-2">
                    <Database className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Supabase PostgreSQL database</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Layers className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>Pinecone vector database</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <Cloud className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    <span>AWS S3 for file storage</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* Security & Compliance */}
        <section className="py-10 md:py-12 bg-muted/30">
          <div className="section-container">
            <div className="max-w-3xl mb-10">
              <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
                Security & Compliance
              </h2>
              <p className="text-muted-foreground">
                Enterprise-grade security measures to protect sensitive government data.
              </p>
            </div>

            <div className="grid md:grid-cols-3 gap-6">
              {[
                {
                  icon: Lock,
                  title: "End-to-End Encryption",
                  description: "All data encrypted in transit and at rest using AES-256 encryption standard.",
                },
                {
                  icon: Users,
                  title: "Role-Based Access Control",
                  description: "Granular permissions system with department-level access controls.",
                },
                {
                  icon: FileText,
                  title: "Audit Logging",
                  description: "Complete audit trail for all document operations and user activities.",
                },
              ].map((item, index) => (
                <div key={index} className="govt-card">
                  <div className="flex items-center justify-center w-12 h-12 bg-primary/10 rounded mb-4">
                    <item.icon className="w-6 h-6 text-primary" />
                  </div>
                  <h3 className="text-lg font-medium text-foreground mb-2">
                    {item.title}
                  </h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    {item.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="py-10 md:py-12 bg-background">
          <div className="section-container">
            <div className="govt-card text-center max-w-2xl mx-auto">
              <Shield className="w-12 h-12 text-primary mx-auto mb-4" />
              <h2 className="text-2xl font-semibold text-foreground mb-3">
                Ready to Get Started?
              </h2>
              <p className="text-muted-foreground mb-6">
                Access the DataTrack portal to begin managing your documents efficiently.
              </p>
              <div className="flex flex-col sm:flex-row gap-3 justify-center">
                <Button variant="govt" size="xl" asChild>
                  <Link href="/login">
                    Login to Portal
                  </Link>
                </Button>
                <Button variant="govt-outline" size="xl" asChild>
                  <Link href="/">
                    Back to Home
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        </section>
      </main>

      <LandingFooter />
    </div>
  )
}
