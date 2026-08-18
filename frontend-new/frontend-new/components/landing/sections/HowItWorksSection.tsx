import { 
  Upload, 
  Cpu, 
  CheckCircle, 
  Send, 
  LayoutDashboard,
  ArrowRight
} from "lucide-react"

const steps = [
  {
    icon: Upload,
    title: "Upload",
    description: "Documents uploaded or received via email",
  },
  {
    icon: Cpu,
    title: "AI Processing",
    description: "OCR extraction and content analysis",
  },
  {
    icon: CheckCircle,
    title: "Validation",
    description: "Automated verification and classification",
  },
  {
    icon: Send,
    title: "Routing",
    description: "Smart distribution to departments",
  },
  {
    icon: LayoutDashboard,
    title: "Dashboard",
    description: "Real-time tracking and reporting",
  },
]

const HowItWorksSection = () => {
  return (
    <section id="how-it-works" className="section-padding section-alt">
      <div className="section-container">
        <div className="max-w-3xl mb-10">
          <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
            How the System Works
          </h2>
          <p className="text-muted-foreground">
            A streamlined workflow from document intake to actionable insights.
          </p>
        </div>

        {/* Desktop Flow */}
        <div className="hidden lg:block">
          <div className="flex items-start justify-between">
            {steps.map((step, index) => (
              <div key={index} className="flex items-start flex-1">
                <div className="flex flex-col items-center text-center flex-1">
                  <div className="flex items-center justify-center w-16 h-16 bg-primary text-primary-foreground rounded mb-4">
                    <step.icon className="w-7 h-7" />
                  </div>
                  <h3 className="text-base font-medium text-foreground mb-1">
                    {step.title}
                  </h3>
                  <p className="text-sm text-muted-foreground max-w-[140px]">
                    {step.description}
                  </p>
                </div>
                {index < steps.length - 1 && (
                  <div className="flex items-center justify-center w-8 mt-6">
                    <ArrowRight className="w-5 h-5 text-border" />
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Mobile/Tablet Flow */}
        <div className="lg:hidden">
          <div className="space-y-4">
            {steps.map((step, index) => (
              <div
                key={index}
                className="flex items-start gap-4 govt-card animate-fade-in"
                style={{ animationDelay: `${index * 100}ms` }}
              >
                <div className="flex items-center justify-center w-12 h-12 bg-primary text-primary-foreground rounded shrink-0">
                  <step.icon className="w-6 h-6" />
                </div>
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-medium text-muted-foreground">
                      Step {index + 1}
                    </span>
                  </div>
                  <h3 className="text-base font-medium text-foreground">
                    {step.title}
                  </h3>
                  <p className="text-sm text-muted-foreground">
                    {step.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

export default HowItWorksSection
