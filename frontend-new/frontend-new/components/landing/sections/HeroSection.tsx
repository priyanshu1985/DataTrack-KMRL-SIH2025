import { Button } from "@/components/ui/button"
import { ArrowRight, Building2 } from "lucide-react"
import Link from "next/link"

const HeroSection = () => {
  return (
    <section className="pt-24 pb-12 md:pt-32 md:pb-20 bg-background relative overflow-hidden">
      <div className="section-container relative z-10">
        <div className="max-w-2xl relative z-10">
            {/* Badge */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-muted border border-border rounded text-sm text-muted-foreground mb-6">
              <Building2 className="w-4 h-4" />
              <span>Government of Kerala • Official System</span>
            </div>

          {/* Title */}
          <h1 className="text-3xl md:text-4xl lg:text-5xl font-semibold text-foreground leading-tight mb-4">
            DataTrack
            <span className="block text-xl md:text-2xl lg:text-3xl font-normal text-muted-foreground mt-2">
              Intelligent Document Automation System
            </span>
          </h1>

          {/* Subtitle */}
          <p className="text-lg text-muted-foreground mb-8 max-w-2xl">
            Streamlining document processing, compliance tracking, and 
            departmental routing for Kochi Metro Rail Limited.
          </p>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row gap-3">
            <Button variant="govt" size="xl" asChild>
              <Link href="/login">
                Login to Internal Portal
                <ArrowRight className="w-4 h-4" />
              </Link>
            </Button>
            <Button variant="govt-outline" size="xl" asChild>
              <Link href="/system-architecture">View System Overview</Link>
            </Button>
          </div>
        </div>

      </div>
      
      {/* Hero Illustration - Positioned absolutely within section */}
      <div className="hidden lg:block absolute right-0 top-28 w-[41vw] h-auto pointer-events-none">
        <img 
          src="https://marketing-image-production.s3.amazonaws.com/uploads/9edfbf2c5e9971a5babde841a88780538c29a928f35e766a6d42f4a6e4f368ddfab72589ca5cd27f3f2b42191d69be915b2ee3697bec48182a5085d3f2bf9083.jpg" 
          alt="Kochi Metro Rail Illustration" 
          className="w-full h-auto transform scale-x-[-1]"
        />
      </div>

      {/* Stats Section */}
      <div className="section-container mt-12 pt-8 border-t border-border">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          {[
            { value: "10,000+", label: "Documents Processed" },
            { value: "12", label: "Departments Connected" },
            { value: "99.9%", label: "System Uptime" },
            { value: "< 2 min", label: "Avg. Processing Time" },
          ].map((stat, index) => (
            <div key={index} className="text-left">
              <p className="text-2xl md:text-3xl font-semibold text-primary">
                {stat.value}
              </p>
              <p className="text-sm text-muted-foreground mt-1">
                {stat.label}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default HeroSection
