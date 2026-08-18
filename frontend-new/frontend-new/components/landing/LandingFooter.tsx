import { FileText } from "lucide-react"

const LandingFooter = () => {
  return (
    <footer className="bg-primary text-primary-foreground">
      <div className="section-container py-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          {/* Logo and Copyright */}
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-8 h-8 bg-primary-foreground/10 rounded">
              <FileText className="w-4 h-4 text-primary-foreground" />
            </div>
            <div className="text-sm">
              <p className="font-medium">© Kochi Metro Rail Limited</p>
              <p className="text-primary-foreground/70 text-xs">Government of Kerala</p>
            </div>
          </div>

          {/* System Info */}
          <div className="flex items-center gap-6 text-sm text-primary-foreground/70">
            <span>DataTrack v1.0</span>
            <span className="hidden sm:inline">|</span>
            <div className="flex items-center gap-3">
              <button className="hover:text-primary-foreground transition-colors font-medium">
                English
              </button>
              <span>|</span>
              <button className="hover:text-primary-foreground transition-colors">
                മലയാളം
              </button>
            </div>
          </div>

          {/* Links */}
          <div className="flex items-center gap-4 text-sm text-primary-foreground/70">
            <a href="#" className="hover:text-primary-foreground transition-colors">
              Privacy Policy
            </a>
            <a href="#" className="hover:text-primary-foreground transition-colors">
              Terms of Use
            </a>
            <a href="#" className="hover:text-primary-foreground transition-colors">
              Contact
            </a>
          </div>
        </div>
      </div>
    </footer>
  )
}

export default LandingFooter
