import type { Metadata } from 'next'
import LandingHeader from '@/components/landing/LandingHeader'
import LandingFooter from '@/components/landing/LandingFooter'
import HeroSection from '@/components/landing/sections/HeroSection'
import ChallengeSection from '@/components/landing/sections/ChallengeSection'
import FeaturesSection from '@/components/landing/sections/FeaturesSection'
import HowItWorksSection from '@/components/landing/sections/HowItWorksSection'
import BenefitsSection from '@/components/landing/sections/BenefitsSection'
import GallerySection from '@/components/landing/sections/GallerySection'
import SecuritySection from '@/components/landing/sections/SecuritySection'

export const metadata: Metadata = {
  title: 'DataTrack - KMRL Document Management System',
  description: 'Intelligent document automation system for Kochi Metro Rail Limited. Streamlining document processing, compliance tracking, and departmental routing with AI-powered features.',
  keywords: 'KMRL, Kochi Metro, document management, automation, AI, compliance, government',
  authors: [{ name: 'Kochi Metro Rail Limited' }],
  openGraph: {
    title: 'DataTrack - KMRL Document Management System',
    description: 'Intelligent document automation system for Kochi Metro Rail Limited',
    type: 'website',
  },
}

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      <LandingHeader />
      <main>
        <HeroSection />
        <ChallengeSection />
        <FeaturesSection />
        <HowItWorksSection />
        <BenefitsSection />
        <GallerySection />
        <SecuritySection />
      </main>
      <LandingFooter />
    </div>
  )
}
