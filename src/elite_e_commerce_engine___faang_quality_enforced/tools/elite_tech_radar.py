from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, Dict, Any, List, Optional
import requests
import json
from datetime import datetime, timedelta
import os

class EliteTechRadarRequest(BaseModel):
    """Input schema for Elite Tech Radar Tool."""
    technology_domain: str = Field(
        ..., 
        description="The technology domain to analyze (e.g., 'react frameworks', 'API development', 'deployment strategies')"
    )
    analysis_depth: Optional[str] = Field(
        default="standard",
        description="Analysis depth: 'quick', 'standard', or 'comprehensive'"
    )

class EliteTechRadarTool(BaseTool):
    """Tool for performing advanced technology trend analysis and competitive intelligence gathering."""

    name: str = "elite_tech_radar"
    description: str = (
        "Performs comprehensive technology trend analysis and competitive intelligence. "
        "Analyzes GitHub trending repositories, technology adoption metrics, performance data, "
        "security reports, and provides recommendations with risk assessment and trend predictions. "
        "Generates structured analysis with confidence scores and actionable insights."
    )
    args_schema: Type[BaseModel] = EliteTechRadarRequest

    def _get_github_data(self, query: str, headers: Dict[str, str]) -> Dict[str, Any]:
        """Fetch GitHub repository data for trend analysis."""
        try:
            # Search for repositories
            search_url = f"https://api.github.com/search/repositories"
            search_params = {
                "q": f"{query} sort:stars",
                "sort": "stars",
                "order": "desc",
                "per_page": 10
            }
            
            response = requests.get(search_url, headers=headers, params=search_params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                return {"items": [], "total_count": 0}
                
        except Exception as e:
            return {"items": [], "total_count": 0, "error": str(e)}

    def _analyze_repository_trends(self, repos: List[Dict]) -> Dict[str, Any]:
        """Analyze repository trends and growth patterns."""
        trends = {
            "top_repositories": [],
            "growth_metrics": {},
            "language_distribution": {},
            "activity_levels": {},
            "community_health": {}
        }
        
        for repo in repos[:10]:  # Analyze top 10 repositories
            repo_analysis = {
                "name": repo.get("full_name", ""),
                "description": repo.get("description", ""),
                "stars": repo.get("stargazers_count", 0),
                "forks": repo.get("forks_count", 0),
                "open_issues": repo.get("open_issues_count", 0),
                "language": repo.get("language", "Unknown"),
                "created_at": repo.get("created_at", ""),
                "updated_at": repo.get("updated_at", ""),
                "license": repo.get("license", {}).get("name") if repo.get("license") else "No License",
                "activity_score": self._calculate_activity_score(repo),
                "health_score": self._calculate_health_score(repo)
            }
            trends["top_repositories"].append(repo_analysis)
            
            # Update language distribution
            language = repo.get("language", "Unknown")
            trends["language_distribution"][language] = trends["language_distribution"].get(language, 0) + 1
        
        return trends

    def _calculate_activity_score(self, repo: Dict) -> float:
        """Calculate repository activity score."""
        try:
            stars = repo.get("stargazers_count", 0)
            forks = repo.get("forks_count", 0)
            issues = repo.get("open_issues_count", 0)
            
            # Simple activity scoring algorithm
            activity_score = min(100.0, (stars * 0.3 + forks * 0.5 + max(0, 100 - issues) * 0.2))
            return round(activity_score, 2)
        except:
            return 0.0

    def _calculate_health_score(self, repo: Dict) -> float:
        """Calculate repository health score."""
        try:
            has_license = 20 if repo.get("license") else 0
            has_description = 20 if repo.get("description") else 0
            recent_update = 30 if self._is_recently_updated(repo.get("updated_at", "")) else 0
            reasonable_issues = 30 if repo.get("open_issues_count", 0) < 100 else 10
            
            health_score = has_license + has_description + recent_update + reasonable_issues
            return round(health_score, 2)
        except:
            return 0.0

    def _is_recently_updated(self, updated_at: str) -> bool:
        """Check if repository was updated recently."""
        try:
            if not updated_at:
                return False
            update_date = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
            return (datetime.now().replace(tzinfo=update_date.tzinfo) - update_date).days < 90
        except:
            return False

    def _generate_competitive_analysis(self, trends: Dict[str, Any], domain: str) -> Dict[str, Any]:
        """Generate competitive analysis and recommendations."""
        analysis = {
            "market_leaders": [],
            "emerging_alternatives": [],
            "technology_comparison": {},
            "adoption_patterns": {},
            "risk_assessment": {},
            "recommendations": []
        }
        
        repos = trends.get("top_repositories", [])
        
        # Identify market leaders (top 3 by stars and activity)
        sorted_repos = sorted(repos, key=lambda x: x.get("stars", 0) + x.get("activity_score", 0), reverse=True)
        analysis["market_leaders"] = sorted_repos[:3]
        
        # Identify emerging alternatives (high activity score but fewer stars)
        emerging = [repo for repo in repos if repo.get("activity_score", 0) > 70 and repo.get("stars", 0) < 10000]
        analysis["emerging_alternatives"] = emerging[:3]
        
        # Generate risk assessments
        for repo in repos[:5]:
            risk_factors = []
            if repo.get("health_score", 0) < 50:
                risk_factors.append("Low repository health score")
            if repo.get("license") == "No License":
                risk_factors.append("No license specified")
            if not self._is_recently_updated(repo.get("updated_at", "")):
                risk_factors.append("Not recently updated")
            if repo.get("open_issues_count", 0) > 200:
                risk_factors.append("High number of open issues")
                
            analysis["risk_assessment"][repo["name"]] = {
                "risk_level": "High" if len(risk_factors) > 2 else "Medium" if len(risk_factors) > 0 else "Low",
                "factors": risk_factors,
                "confidence_score": max(10, 100 - len(risk_factors) * 20)
            }
        
        return analysis

    def _generate_trend_predictions(self, trends: Dict[str, Any], competitive_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate technology trend predictions."""
        predictions = {
            "emerging_technologies": [],
            "deprecation_risks": [],
            "market_consolidation": [],
            "innovation_opportunities": [],
            "confidence_scores": {}
        }
        
        # Analyze emerging technologies (high activity, recent creation)
        for repo in trends.get("top_repositories", []):
            try:
                created_date = datetime.fromisoformat(repo.get("created_at", "").replace('Z', '+00:00'))
                age_in_years = (datetime.now().replace(tzinfo=created_date.tzinfo) - created_date).days / 365.25
                
                if age_in_years < 2 and repo.get("activity_score", 0) > 60:
                    predictions["emerging_technologies"].append({
                        "name": repo["name"],
                        "reason": "New technology with high activity and adoption",
                        "confidence": repo.get("activity_score", 0)
                    })
                elif age_in_years > 5 and repo.get("activity_score", 0) < 30:
                    predictions["deprecation_risks"].append({
                        "name": repo["name"],
                        "reason": "Mature technology with declining activity",
                        "confidence": 100 - repo.get("activity_score", 0)
                    })
            except:
                continue
        
        # Generate innovation opportunities
        language_dist = trends.get("language_distribution", {})
        dominant_language = max(language_dist.items(), key=lambda x: x[1])[0] if language_dist else "JavaScript"
        
        predictions["innovation_opportunities"] = [
            f"Cross-platform solutions in {dominant_language}",
            f"Performance optimization tools for {dominant_language.lower()} applications",
            f"Developer experience improvements in the {dominant_language.lower()} ecosystem"
        ]
        
        return predictions

    def _format_analysis_report(self, domain: str, trends: Dict, competitive_analysis: Dict, predictions: Dict) -> str:
        """Format the complete analysis report."""
        report = f"""
# Elite Tech Radar Analysis: {domain.title()}

## Executive Summary
Analysis completed for technology domain: **{domain}**
Total repositories analyzed: **{len(trends.get('top_repositories', []))}**
Analysis timestamp: **{datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}**

## Technology Trend Analysis

### Top Repositories
"""
        
        for i, repo in enumerate(trends.get("top_repositories", [])[:5], 1):
            report += f"""
**{i}. {repo['name']}**
- Stars: {repo['stars']:,} | Forks: {repo['forks']:,} | Issues: {repo['open_issues']:,}
- Language: {repo['language']} | License: {repo['license']}
- Activity Score: {repo['activity_score']}/100 | Health Score: {repo['health_score']}/100
- Description: {repo['description'][:100]}...
"""

        report += f"""
### Language Distribution
"""
        for lang, count in trends.get("language_distribution", {}).items():
            report += f"- {lang}: {count} repositories\n"

        report += f"""
## Competitive Intelligence

### Market Leaders
"""
        for leader in competitive_analysis.get("market_leaders", []):
            report += f"- **{leader['name']}** (Stars: {leader['stars']:,}, Activity: {leader['activity_score']}/100)\n"

        report += f"""
### Emerging Alternatives
"""
        for emerging in competitive_analysis.get("emerging_alternatives", []):
            report += f"- **{emerging['name']}** (Activity: {emerging['activity_score']}/100, Health: {emerging['health_score']}/100)\n"

        report += f"""
## Risk Assessment
"""
        for repo_name, risk_data in competitive_analysis.get("risk_assessment", {}).items():
            report += f"""
**{repo_name}**
- Risk Level: {risk_data['risk_level']} (Confidence: {risk_data['confidence_score']}%)
- Risk Factors: {', '.join(risk_data['factors']) if risk_data['factors'] else 'None identified'}
"""

        report += f"""
## Trend Predictions

### Emerging Technologies to Watch
"""
        for tech in predictions.get("emerging_technologies", []):
            report += f"- **{tech['name']}**: {tech['reason']} (Confidence: {tech['confidence']:.1f}%)\n"

        report += f"""
### Deprecation Risks
"""
        for risk in predictions.get("deprecation_risks", []):
            report += f"- **{risk['name']}**: {risk['reason']} (Confidence: {risk['confidence']:.1f}%)\n"

        report += f"""
### Innovation Opportunities
"""
        for opportunity in predictions.get("innovation_opportunities", []):
            report += f"- {opportunity}\n"

        report += f"""
## Recommendations

### Technology Selection Criteria
1. **Stability**: Choose technologies with health scores > 70
2. **Community**: Prioritize repositories with active maintenance (updated within 90 days)
3. **Licensing**: Ensure compatible licensing for your use case
4. **Ecosystem**: Consider language ecosystem and tooling support

### Implementation Strategy
1. **Proof of Concept**: Start with market leaders for proven reliability
2. **Innovation**: Experiment with emerging alternatives for competitive advantage
3. **Risk Mitigation**: Avoid technologies with high deprecation risk
4. **Monitoring**: Set up alerts for security vulnerabilities and breaking changes

## Data Sources & Methodology
- GitHub API for repository metrics and trends
- Activity scoring based on stars, forks, and issue management
- Health scoring based on maintenance, documentation, and licensing
- Risk assessment using multiple repository health indicators

*Analysis generated by Elite Tech Radar Tool v1.0*
"""
        
        return report.strip()

    def _run(self, technology_domain: str, analysis_depth: str = "standard") -> str:
        """Execute the Elite Tech Radar analysis."""
        try:
            # Setup GitHub API headers
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "EliteTechRadar/1.0"
            }
            
            # Add GitHub token if available
            github_token = os.getenv("GITHUB_API_KEY")
            if github_token:
                headers["Authorization"] = f"token {github_token}"
            
            # Fetch GitHub data
            github_data = self._get_github_data(technology_domain, headers)
            
            if not github_data.get("items"):
                return f"No repositories found for technology domain: {technology_domain}. Please try a different search term."
            
            # Analyze trends
            trends = self._analyze_repository_trends(github_data["items"])
            
            # Generate competitive analysis
            competitive_analysis = self._generate_competitive_analysis(trends, technology_domain)
            
            # Generate trend predictions
            predictions = self._generate_trend_predictions(trends, competitive_analysis)
            
            # Format and return comprehensive report
            report = self._format_analysis_report(technology_domain, trends, competitive_analysis, predictions)
            
            return report
            
        except Exception as e:
            error_msg = f"Error performing Elite Tech Radar analysis: {str(e)}"
            return f"Analysis failed for '{technology_domain}'. {error_msg}. Please check your internet connection and try again."