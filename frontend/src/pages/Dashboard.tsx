import React from 'react';
import { Link } from 'react-router-dom';
import { 
  ArrowRight, 
  Shield, 
  Zap, 
  Brain, 
  FileText, 
  MessageSquare, 
  BarChart3,
  CheckCircle,
  Star,
  Users,
  Globe,
  Lock
} from 'lucide-react';

const Dashboard = () => {
  const features = [
    {
      icon: <Brain className="w-8 h-8" />,
      title: "AI-Powered Analysis",
      description: "Advanced machine learning algorithms analyze your documents for compliance gaps and audit readiness."
    },
    {
      icon: <Shield className="w-8 h-8" />,
      title: "Multi-Framework Support",
      description: "Support for SOX, GDPR, ISO 27001, and other major compliance frameworks in one unified platform."
    },
    {
      icon: <Zap className="w-8 h-8" />,
      title: "Real-time Insights",
      description: "Get instant feedback and recommendations as you upload and analyze your compliance documents."
    },
    {
      icon: <MessageSquare className="w-8 h-8" />,
      title: "Intelligent Chat",
      description: "Ask questions about your compliance status and get detailed, contextual answers from our AI."
    }
  ];

  const stats = [
    { number: "99.9%", label: "Accuracy Rate" },
    { number: "50+", label: "Frameworks Supported" },
    { number: "10k+", label: "Documents Processed" },
    { number: "24/7", label: "Availability" }
  ];

  const testimonials = [
    {
      name: "Sarah Johnson",
      role: "Compliance Director",
      company: "TechCorp Inc.",
      content: "AuditCore transformed our compliance process. What used to take weeks now takes hours.",
      rating: 5
    },
    {
      name: "Michael Chen",
      role: "Risk Manager", 
      company: "Global Finance Ltd.",
      content: "The AI insights are incredibly accurate. It caught compliance gaps we completely missed.",
      rating: 5
    }
  ];

  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden">
        <div className="max-w-7xl mx-auto px-6 py-20">
          <div className="text-center">
            <div className="float mb-8">
              <div className="inline-flex items-center px-4 py-2 glass rounded-full text-white/90 text-sm font-medium">
                <Star className="w-4 h-4 mr-2" />
                AI-Powered Compliance Platform
              </div>
            </div>
            
            <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 leading-tight">
              Audit Readiness
              <br />
              <span className="bg-gradient-to-r from-white to-white/70 bg-clip-text text-transparent">
                Made Simple
              </span>
            </h1>
            
            <p className="text-xl text-white/80 mb-10 max-w-3xl mx-auto leading-relaxed">
              Transform your compliance workflow with AI-powered document analysis, 
              real-time insights, and intelligent audit preparation tools.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-16">
              <Link 
                to="/upload"
                className="glass px-8 py-4 rounded-2xl text-white font-semibold hover:glow-hover flex items-center space-x-2 group"
              >
                <span>Get Started</span>
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>
              
              <Link 
                to="/query"
                className="px-8 py-4 rounded-2xl text-white font-semibold border border-white/20 hover:glass flex items-center space-x-2"
              >
                <MessageSquare className="w-5 h-5" />
                <span>Try AI Chat</span>
              </Link>
            </div>

            {/* Organized Floating Elements - Below Buttons */}
            <div className="flex items-center justify-center">
              <div className="glass w-16 h-16 rounded-2xl flex items-center justify-center float opacity-60 mx-6">
                <FileText className="w-7 h-7 text-white" />
              </div>
              <div className="glass w-16 h-16 rounded-2xl flex items-center justify-center float opacity-70 mx-6" style={{ animationDelay: '1s' }}>
                <Shield className="w-7 h-7 text-white" />
              </div>
              <div className="glass w-16 h-16 rounded-2xl flex items-center justify-center float opacity-60 mx-6" style={{ animationDelay: '2s' }}>
                <BarChart3 className="w-7 h-7 text-white" />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            {stats.map((stat, index) => (
              <div key={index} className="text-center glass-card rounded-2xl p-6">
                <div className="text-3xl md:text-4xl font-bold text-white mb-2">
                  {stat.number}
                </div>
                <div className="text-white/70 font-medium">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Powerful Features
            </h2>
            <p className="text-xl text-white/70 max-w-2xl mx-auto">
              Everything you need to streamline your compliance process and ensure audit readiness.
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8">
            {features.map((feature, index) => (
              <div key={index} className="glass-card rounded-2xl p-8 hover:glow-hover group">
                <div className="text-white mb-4 group-hover:scale-110 transition-transform">
                  {feature.icon}
                </div>
                <h3 className="text-2xl font-bold text-white mb-4">
                  {feature.title}
                </h3>
                <p className="text-white/70 leading-relaxed">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Quick Actions */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Quick Actions
            </h2>
            <p className="text-xl text-white/70">
              Jump right into the most common tasks
            </p>
          </div>
          
          <div className="grid md:grid-cols-3 gap-8">
            <Link to="/upload" className="glass-card rounded-2xl p-8 hover:glow-hover group text-center">
              <FileText className="w-12 h-12 text-white mx-auto mb-4 group-hover:scale-110 transition-transform" />
              <h3 className="text-xl font-bold text-white mb-2">Upload Documents</h3>
              <p className="text-white/70">Upload and analyze your compliance documents</p>
            </Link>
            
            <Link to="/query" className="glass-card rounded-2xl p-8 hover:glow-hover group text-center">
              <MessageSquare className="w-12 h-12 text-white mx-auto mb-4 group-hover:scale-110 transition-transform" />
              <h3 className="text-xl font-bold text-white mb-2">Ask Questions</h3>
              <p className="text-white/70">Get instant answers about your compliance status</p>
            </Link>
            
            <Link to="/analytics" className="glass-card rounded-2xl p-8 hover:glow-hover group text-center">
              <BarChart3 className="w-12 h-12 text-white mx-auto mb-4 group-hover:scale-110 transition-transform" />
              <h3 className="text-xl font-bold text-white mb-2">View Analytics</h3>
              <p className="text-white/70">Monitor your compliance metrics and trends</p>
            </Link>
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Trusted by Teams
            </h2>
            <p className="text-xl text-white/70">
              See what our users are saying about AuditCore
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-8">
            {testimonials.map((testimonial, index) => (
              <div key={index} className="glass-card rounded-2xl p-8">
                <div className="flex items-center mb-4">
                  {[...Array(testimonial.rating)].map((_, i) => (
                    <Star key={i} className="w-5 h-5 text-yellow-400 fill-current" />
                  ))}
                </div>
                <p className="text-white/90 text-lg mb-6 italic">
                  "{testimonial.content}"
                </p>
                <div className="flex items-center">
                  <div className="w-12 h-12 glass rounded-full flex items-center justify-center mr-4">
                    <Users className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <div className="text-white font-semibold">{testimonial.name}</div>
                    <div className="text-white/70 text-sm">{testimonial.role}, {testimonial.company}</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20">
        <div className="max-w-4xl mx-auto px-6 text-center">
          <div className="glass-card rounded-3xl p-12">
            <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
              Ready to Get Started?
            </h2>
            <p className="text-xl text-white/70 mb-10">
              Join thousands of organizations using AuditCore to streamline their compliance processes.
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link 
                to="/upload"
                className="glass px-8 py-4 rounded-2xl text-white font-semibold hover:glow-hover flex items-center justify-center space-x-2 group"
              >
                <span>Start Free Trial</span>
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>
              <Link 
                to="/compliance"
                className="px-8 py-4 rounded-2xl text-white font-semibold border border-white/20 hover:glass flex items-center justify-center space-x-2"
              >
                <Shield className="w-5 h-5" />
                <span>View Compliance</span>
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Dashboard;