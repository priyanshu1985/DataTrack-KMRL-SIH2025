'use client'

import { useState, useEffect } from "react"
import { ChevronLeft, ChevronRight } from "lucide-react"

const GallerySection = () => {
  const [currentSlide, setCurrentSlide] = useState(0)
  const [isAutoPlaying] = useState(true)

  // Government/PSU style gallery images - document management, metro operations, digital initiatives
  const galleryImages = [
    {
      id: 1,
      title: "Kochi Metro Interior",
      description: "Modern metro interior for comfortable travel",
      url: "https://kochimetro.org/wp-content/uploads/2018/03/a-5.jpg",
    },
    {
      id: 2,
      title: "Fit India Cyclothon",
      description: "KMRL promoting health and fitness initiatives",
      url: "https://s3-ap-south-1.amazonaws.com/kmrldata/wp-content/uploads/2017/10/02070130/KMRL_FIT_INDIA.jpg",
    },
    {
      id: 3,
      title: "Kochi Metro",
      description: "State-of-the-art metro infrastructure",
      url: "https://kochimetro.org/wp-content/uploads/2018/03/a-87.jpg",
    },
    {
      id: 4,
      title: "Lady Loco Pilots",
      description: "Women empowerment in metro operations",
      url: "https://kochimetro.org/wp-content/uploads/2017/12/IMG_1119.jpg",
    }
  ]

  // Auto-play carousel
  useEffect(() => {
    if (!isAutoPlaying) return
    
    const interval = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % galleryImages.length)
    }, 5000) // Change every 5 seconds

    return () => clearInterval(interval)
  }, [isAutoPlaying, galleryImages.length])

  const goToSlide = (index: number) => {
    setCurrentSlide(index)
  }

  const nextSlide = () => {
    setCurrentSlide((prev) => (prev + 1) % galleryImages.length)
  }

  const prevSlide = () => {
    setCurrentSlide((prev) => (prev - 1 + galleryImages.length) % galleryImages.length)
  }

  return (
    <section id="gallery" className="py-8 md:py-12 bg-section-alt">
      <div className="section-container">
        {/* Section Header - Government Style */}
        <div className="text-center mb-8">
          <div className="inline-block px-4 py-1 bg-primary/10 border border-primary/20 rounded mb-3">
            <span className="text-sm font-medium text-primary uppercase tracking-wider">
              Photo Gallery
            </span>
          </div>
          <h2 className="text-2xl md:text-3xl font-bold text-foreground mb-3">
            DataTrack in Action
          </h2>
          <p className="text-base text-muted-foreground max-w-2xl mx-auto">
            Empowering Kochi Metro Rail Limited with cutting-edge document automation technology
          </p>
        </div>

        {/* Auto-Changing Carousel - Government Portal Style */}
        <div className="relative max-w-4xl mx-auto">
          {/* Main Carousel */}
          <div className="relative aspect-[16/9] bg-card border-2 border-border overflow-hidden">
            {galleryImages.map((image, index) => (
              <div
                key={image.id}
                className={`absolute inset-0 transition-opacity duration-1000 ${
                  index === currentSlide ? "opacity-100" : "opacity-0"
                }`}
              >
                <img
                  src={image.url}
                  alt={image.title}
                  className="w-full h-full object-cover"
                />
                {/* Image Caption Overlay - Government Style */}
                <div className="absolute bottom-0 left-0 right-0 bg-background/95 border-t-2 border-primary p-4">
                  <h3 className="text-lg font-semibold text-foreground mb-1">
                    {image.title}
                  </h3>
                  <p className="text-sm text-muted-foreground">
                    {image.description}
                  </p>
                </div>
              </div>
            ))}

            {/* Navigation Arrows - Government Style */}
            <button
              onClick={prevSlide}
              className="absolute left-4 top-1/2 -translate-y-1/2 p-3 bg-background border-2 border-border text-foreground hover:bg-primary hover:text-primary-foreground hover:border-primary transition-all"
              aria-label="Previous image"
            >
              <ChevronLeft className="w-6 h-6" />
            </button>
            <button
              onClick={nextSlide}
              className="absolute right-4 top-1/2 -translate-y-1/2 p-3 bg-background border-2 border-border text-foreground hover:bg-primary hover:text-primary-foreground hover:border-primary transition-all"
              aria-label="Next image"
            >
              <ChevronRight className="w-6 h-6" />
            </button>
          </div>

          {/* Thumbnail Navigation - PSU Style */}
          <div className="mt-3 flex justify-center gap-2">
            {galleryImages.map((image, index) => (
              <button
                key={image.id}
                onClick={() => goToSlide(index)}
                className={`w-16 h-11 border-2 overflow-hidden transition-all ${
                  index === currentSlide
                    ? "border-primary ring-2 ring-primary ring-offset-2"
                    : "border-border hover:border-primary"
                }`}
              >
                <img
                  src={image.url}
                  alt={`Thumbnail ${index + 1}`}
                  className="w-full h-full object-cover"
                />
              </button>
            ))}
          </div>

          {/* Slide Indicators - Government Style */}
          <div className="mt-3 flex items-center justify-center gap-2">
            {galleryImages.map((_, index) => (
              <button
                key={index}
                onClick={() => goToSlide(index)}
                className={`h-2 transition-all border border-border ${
                  index === currentSlide
                    ? "w-8 bg-primary"
                    : "w-2 bg-muted hover:bg-primary/50"
                }`}
                aria-label={`Go to slide ${index + 1}`}
              />
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

export default GallerySection
