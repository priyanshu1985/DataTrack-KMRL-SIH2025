import { 
  Lock, 
  FileText, 
  HardDrive, 
  Shield 
} from "lucide-react"

const securityFeatures = [
  {
    icon: Lock,
    title: "Role-Based Access Control",
    description:
      "Granular permissions ensure users only access documents relevant to their role and department.",
  },
  {
    icon: FileText,
    title: "Comprehensive Audit Logs",
    description:
      "Every action is logged with timestamps, user details, and changes for complete accountability.",
  },
  {
    icon: HardDrive,
    title: "Secure Storage",
    description:
      "Documents encrypted at rest and in transit with government-grade security standards.",
  },
  {
    icon: Shield,
    title: "Govt-Compliant Design",
    description:
      "Built to meet Indian government IT security guidelines and data protection requirements.",
  },
]

const SecuritySection = () => {
  return (
    <section id="security" className="section-padding bg-background">
      <div className="section-container">
        <div className="grid lg:grid-cols-2 gap-12 items-start">
          {/* Left Column - Content */}
          <div>
            <h2 className="text-2xl md:text-3xl font-semibold text-foreground mb-3">
              Security & Governance
            </h2>
            <p className="text-muted-foreground mb-8">
              DataTrack is built with security at its core, meeting the 
              stringent requirements of government digital infrastructure.
            </p>

            <div className="space-y-5">
              {securityFeatures.map((feature, index) => (
                <div
                  key={index}
                  className="flex gap-4 animate-fade-in"
                  style={{ animationDelay: `${index * 100}ms` }}
                >
                  <div className="flex items-center justify-center w-10 h-10 bg-primary/10 rounded shrink-0">
                    <feature.icon className="w-5 h-5 text-primary" />
                  </div>
                  <div>
                    <h3 className="text-base font-medium text-foreground mb-1">
                      {feature.title}
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      {feature.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Right Column - Compliance Badge */}
          <div className="lg:sticky lg:top-24">
            <div className="govt-card bg-primary text-primary-foreground border-primary">
              <div className="flex items-center gap-3 mb-6">
                <Shield className="w-8 h-8" />
                <span className="text-lg font-medium">
                  Government Security Standards
                </span>
              </div>
              
              <div className="space-y-4">
                <div className="flex items-center justify-between py-3 border-b border-primary-foreground/20">
                  <span className="text-sm">Data Encryption</span>
                  <span className="text-sm font-medium text-secondary">AES-256</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-primary-foreground/20">
                  <span className="text-sm">Access Control</span>
                  <span className="text-sm font-medium text-secondary">RBAC Enabled</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-primary-foreground/20">
                  <span className="text-sm">Audit Compliance</span>
                  <span className="text-sm font-medium text-secondary">Full Logging</span>
                </div>
                <div className="flex items-center justify-between py-3">
                  <span className="text-sm">Data Residency</span>
                  <span className="text-sm font-medium text-secondary">India Only</span>
                </div>
              </div>

              <div className="mt-6 pt-6 border-t border-primary-foreground/20">
                <p className="text-xs text-primary-foreground/70">
                  Compliant with Government of India IT Security Guidelines
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

export default SecuritySection
