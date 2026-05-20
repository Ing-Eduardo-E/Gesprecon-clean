import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { LucideIcon } from "lucide-react"
import { cn } from "@/lib/utils"
import { Card, CardContent } from "@/components/ui/card"

const statsCardVariants = cva(
  "relative overflow-hidden border-0 shadow-sm gesprecon-stats-card",
  {
    variants: {
      variant: {
        default: "bg-white dark:bg-slate-800/90",
        primary: "bg-white dark:bg-slate-800/90",
        secondary: "bg-white dark:bg-slate-800/90",
        accent: "bg-white dark:bg-slate-800/90",
        neutral: "bg-white dark:bg-slate-800/90",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

const iconVariants = cva(
  "rounded-full flex items-center justify-center transition-transform duration-300 group-hover:scale-110",
  {
    variants: {
      variant: {
        default: "bg-slate-100 dark:bg-slate-700/60 text-slate-600 dark:text-slate-300",
        primary: "bg-blue-100 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400",
        secondary: "bg-green-100 dark:bg-green-900/40 text-green-600 dark:text-green-400",
        accent: "bg-purple-100 dark:bg-purple-900/40 text-purple-600 dark:text-purple-400",
        neutral: "bg-slate-100 dark:bg-slate-700/60 text-slate-600 dark:text-slate-300",
      },
      size: {
        sm: "w-8 h-8",
        md: "w-10 h-10",
        lg: "w-12 h-12",
      }
    },
    defaultVariants: {
      variant: "default",
      size: "md",
    },
  }
)

export interface StatsCardProps 
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof statsCardVariants> {
  title: string
  value: string | number
  description?: string
  icon?: LucideIcon
  trend?: {
    value: string
    type: 'positive' | 'negative' | 'neutral'
  }
  iconSize?: VariantProps<typeof iconVariants>['size']
}

const StatsCard = React.forwardRef<HTMLDivElement, StatsCardProps>(
  ({ 
    className, 
    variant, 
    title, 
    value, 
    description, 
    icon: Icon, 
    trend,
    iconSize = "md",
    ...props 
  }, ref) => {
    
    const getTrendColor = (type: 'positive' | 'negative' | 'neutral') => {
      switch (type) {
        case 'positive':
          return 'text-green-600 dark:text-green-400'
        case 'negative':
          return 'text-red-600 dark:text-red-400'
        default:
          return 'text-slate-500 dark:text-slate-400'
      }
    }

    return (
      <Card
        ref={ref}
        className={cn(statsCardVariants({ variant }), "group", className)}
        {...props}
      >
        <CardContent className="p-6">
          <div className="flex items-start justify-between">
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-slate-500 dark:text-slate-400 mb-1 truncate">
                {title}
              </p>
              <p className="text-2xl font-bold text-slate-900 dark:text-white mb-1">
                {typeof value === 'number' ? value.toLocaleString('es-CO') : value}
              </p>
              {trend && (
                <div className="flex items-center text-sm">
                  <span className={cn("font-medium", getTrendColor(trend.type))}>
                    {trend.value}
                  </span>
                  {description && (
                    <span className="text-slate-500 dark:text-slate-400 ml-1">
                      {description}
                    </span>
                  )}
                </div>
              )}
              {!trend && description && (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {description}
                </p>
              )}
            </div>
            
            {Icon && (
              <div className={cn(iconVariants({ variant, size: iconSize }))}>
                <Icon className="w-5 h-5" />
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    )
  }
)

StatsCard.displayName = "StatsCard"

export { StatsCard, statsCardVariants }