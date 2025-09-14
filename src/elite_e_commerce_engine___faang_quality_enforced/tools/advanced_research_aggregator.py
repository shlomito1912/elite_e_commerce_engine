from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, Dict, Any, List, Optional
import requests
import json
from datetime import datetime, timedelta

class AdvancedResearchAggregatorInput(BaseModel):
    """Input schema for Advanced Research Aggregator Tool."""
    research_topic: str = Field(..., description="The topic to research comprehensively")
    research_depth: str = Field(
        default="basic", 
        description="Research depth level: basic, advanced, or expert"
    )
    days_back: int = Field(
        default=365, 
        description="How many days back to search for recent content (default: 365)"
    )
    max_results_per_source: int = Field(
        default=10, 
        description="Maximum number of results per source (default: 10)"
    )

class AdvancedResearchAggregatorTool(BaseTool):
    """Tool for comprehensive research across multiple safe public sources."""

    name: str = "advanced_research_aggregator"
    description: str = (
        "Performs comprehensive research on a given topic by searching across multiple "
        "safe public sources including GitHub repositories, technical documentation, "
        "and development resources. Returns aggregated insights with source URLs, "
        "confidence levels, and actionable recommendations."
    )
    args_schema: Type[BaseModel] = AdvancedResearchAggregatorInput

    def _run(self, research_topic: str, research_depth: str = "basic", 
             days_back: int = 365, max_results_per_source: int = 10) -> str:
        """Execute comprehensive research aggregation."""
        try:
            # Calculate date range for recent content
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)
            date_filter = start_date.strftime("%Y-%m-%d")
            
            results = {
                "research_topic": research_topic,
                "research_depth": research_depth,
                "search_date": end_date.strftime("%Y-%m-%d %H:%M:%S"),
                "date_range": f"Since {date_filter}",
                "sources": {},
                "aggregated_insights": {},
                "recommendations": []
            }

            # 1. GitHub Repository Search
            github_results = self._search_github_repos(
                research_topic, max_results_per_source, date_filter
            )
            if github_results:
                results["sources"]["github_repositories"] = github_results

            # 2. GitHub Code Search
            code_results = self._search_github_code(
                research_topic, max_results_per_source
            )
            if code_results:
                results["sources"]["code_examples"] = code_results

            # 3. Technical Documentation Search (using GitHub for documentation repos)
            docs_results = self._search_documentation(
                research_topic, max_results_per_source, date_filter
            )
            if docs_results:
                results["sources"]["documentation"] = docs_results

            # 4. Aggregate insights based on research depth
            insights = self._aggregate_insights(results["sources"], research_depth)
            results["aggregated_insights"] = insights

            # 5. Generate recommendations
            recommendations = self._generate_recommendations(insights, research_depth)
            results["recommendations"] = recommendations

            # 6. Calculate overall confidence
            results["overall_confidence"] = self._calculate_confidence(results["sources"])

            return json.dumps(results, indent=2)

        except Exception as e:
            return f"Error performing research aggregation: {str(e)}"

    def _search_github_repos(self, topic: str, max_results: int, date_filter: str) -> Dict[str, Any]:
        """Search GitHub repositories for the topic."""
        try:
            # Search for repositories with recent activity
            query = f"{topic} pushed:>{date_filter}"
            url = "https://api.github.com/search/repositories"
            params = {
                "q": query,
                "sort": "stars",
                "order": "desc",
                "per_page": min(max_results, 100)
            }
            
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "AdvancedResearchAggregator/1.0"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                repos = []
                for item in data.get("items", [])[:max_results]:
                    repo_info = {
                        "name": item["full_name"],
                        "description": item.get("description", "No description"),
                        "url": item["html_url"],
                        "stars": item["stargazers_count"],
                        "forks": item["forks_count"],
                        "language": item.get("language", "Unknown"),
                        "last_updated": item["updated_at"],
                        "confidence_score": min(100, (item["stargazers_count"] // 10) + 50),
                        "topics": item.get("topics", [])
                    }
                    repos.append(repo_info)
                
                return {
                    "source_type": "GitHub Repositories",
                    "total_found": data.get("total_count", 0),
                    "results_returned": len(repos),
                    "data": repos,
                    "search_confidence": 85
                }
            else:
                return {
                    "source_type": "GitHub Repositories",
                    "error": f"API request failed with status {response.status_code}",
                    "search_confidence": 0
                }
                
        except Exception as e:
            return {
                "source_type": "GitHub Repositories",
                "error": f"Search failed: {str(e)}",
                "search_confidence": 0
            }

    def _search_github_code(self, topic: str, max_results: int) -> Dict[str, Any]:
        """Search GitHub code for examples related to the topic."""
        try:
            # Search for code files
            query = f"{topic} extension:py OR extension:js OR extension:md"
            url = "https://api.github.com/search/code"
            params = {
                "q": query,
                "sort": "indexed",
                "order": "desc",
                "per_page": min(max_results, 100)
            }
            
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "AdvancedResearchAggregator/1.0"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                code_examples = []
                for item in data.get("items", [])[:max_results]:
                    example_info = {
                        "filename": item["name"],
                        "repository": item["repository"]["full_name"],
                        "url": item["html_url"],
                        "path": item["path"],
                        "language": item.get("language", "Unknown"),
                        "repository_stars": item["repository"]["stargazers_count"],
                        "confidence_score": min(100, (item["repository"]["stargazers_count"] // 5) + 40)
                    }
                    code_examples.append(example_info)
                
                return {
                    "source_type": "Code Examples",
                    "total_found": data.get("total_count", 0),
                    "results_returned": len(code_examples),
                    "data": code_examples,
                    "search_confidence": 75
                }
            else:
                return {
                    "source_type": "Code Examples",
                    "error": f"API request failed with status {response.status_code}",
                    "search_confidence": 0
                }
                
        except Exception as e:
            return {
                "source_type": "Code Examples",
                "error": f"Search failed: {str(e)}",
                "search_confidence": 0
            }

    def _search_documentation(self, topic: str, max_results: int, date_filter: str) -> Dict[str, Any]:
        """Search for documentation repositories."""
        try:
            # Search for documentation-focused repositories
            query = f"{topic} docs OR documentation OR guide pushed:>{date_filter}"
            url = "https://api.github.com/search/repositories"
            params = {
                "q": query,
                "sort": "updated",
                "order": "desc",
                "per_page": min(max_results, 50)
            }
            
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "AdvancedResearchAggregator/1.0"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                docs = []
                for item in data.get("items", [])[:max_results]:
                    # Filter for likely documentation repositories
                    name_lower = item["name"].lower()
                    desc_lower = (item.get("description") or "").lower()
                    
                    is_docs = any(keyword in name_lower or keyword in desc_lower 
                                for keyword in ["docs", "documentation", "guide", "tutorial", "api", "reference"])
                    
                    if is_docs:
                        doc_info = {
                            "name": item["full_name"],
                            "description": item.get("description", "No description"),
                            "url": item["html_url"],
                            "stars": item["stargazers_count"],
                            "last_updated": item["updated_at"],
                            "language": item.get("language", "Markdown"),
                            "confidence_score": min(100, (item["stargazers_count"] // 5) + 60),
                            "topics": item.get("topics", [])
                        }
                        docs.append(doc_info)
                
                return {
                    "source_type": "Documentation",
                    "total_found": len(docs),
                    "results_returned": len(docs),
                    "data": docs,
                    "search_confidence": 70
                }
            else:
                return {
                    "source_type": "Documentation",
                    "error": f"API request failed with status {response.status_code}",
                    "search_confidence": 0
                }
                
        except Exception as e:
            return {
                "source_type": "Documentation",
                "error": f"Search failed: {str(e)}",
                "search_confidence": 0
            }

    def _aggregate_insights(self, sources: Dict[str, Any], depth: str) -> Dict[str, Any]:
        """Aggregate insights from all sources based on research depth."""
        insights = {
            "trending_technologies": [],
            "popular_frameworks": [],
            "best_practices": [],
            "performance_patterns": [],
            "security_considerations": []
        }

        try:
            all_repos = []
            all_topics = []
            languages = {}

            # Collect data from all sources
            for source_key, source_data in sources.items():
                if isinstance(source_data, dict) and "data" in source_data:
                    for item in source_data["data"]:
                        if "topics" in item:
                            all_topics.extend(item["topics"])
                        if "language" in item and item["language"]:
                            lang = item["language"]
                            languages[lang] = languages.get(lang, 0) + 1
                        all_repos.append(item)

            # Sort repositories by confidence/popularity
            all_repos.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)

            # Extract trending technologies (based on topics and languages)
            topic_counts = {}
            for topic in all_topics:
                topic_counts[topic] = topic_counts.get(topic, 0) + 1
            
            trending = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:10]
            insights["trending_technologies"] = [{"name": t[0], "frequency": t[1]} for t in trending]

            # Popular frameworks (based on language distribution)
            popular_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]
            insights["popular_frameworks"] = [{"language": l[0], "count": l[1]} for l in popular_langs]

            # Best practices (high-confidence repositories)
            high_confidence_repos = [r for r in all_repos if r.get("confidence_score", 0) > 70][:5]
            insights["best_practices"] = [
                {
                    "source": repo["name"],
                    "url": repo["url"],
                    "description": repo.get("description", "No description")[:100] + "...",
                    "confidence": repo.get("confidence_score", 0)
                }
                for repo in high_confidence_repos
            ]

            # Add depth-specific analysis
            if depth in ["advanced", "expert"]:
                insights["detailed_analysis"] = {
                    "total_sources_analyzed": len(all_repos),
                    "average_confidence": sum(r.get("confidence_score", 0) for r in all_repos) / len(all_repos) if all_repos else 0,
                    "source_distribution": {k: len(v.get("data", [])) for k, v in sources.items() if isinstance(v, dict)}
                }

            if depth == "expert":
                insights["expert_recommendations"] = {
                    "high_activity_repos": [r for r in all_repos if r.get("stars", 0) > 1000][:3],
                    "recent_innovations": [r for r in all_repos if "2024" in r.get("last_updated", "")][:3]
                }

        except Exception as e:
            insights["aggregation_error"] = str(e)

        return insights

    def _generate_recommendations(self, insights: Dict[str, Any], depth: str) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on insights."""
        recommendations = []

        try:
            # Technology recommendations
            if insights.get("trending_technologies"):
                top_tech = insights["trending_technologies"][0]
                recommendations.append({
                    "category": "Technology Trend",
                    "recommendation": f"Consider exploring {top_tech['name']} as it appears frequently in recent projects",
                    "confidence": 80,
                    "action_items": [
                        f"Research {top_tech['name']} documentation",
                        "Look for integration examples",
                        "Assess compatibility with current tech stack"
                    ]
                })

            # Framework recommendations
            if insights.get("popular_frameworks"):
                top_framework = insights["popular_frameworks"][0]
                recommendations.append({
                    "category": "Framework Selection",
                    "recommendation": f"{top_framework['language']} appears to be the most popular choice for this topic",
                    "confidence": 75,
                    "action_items": [
                        f"Evaluate {top_framework['language']} ecosystem",
                        "Compare with alternative languages",
                        "Consider team expertise and learning curve"
                    ]
                })

            # Best practices recommendations
            if insights.get("best_practices"):
                top_practice = insights["best_practices"][0]
                recommendations.append({
                    "category": "Implementation Best Practices",
                    "recommendation": f"Study implementation patterns from {top_practice['source']}",
                    "confidence": top_practice.get("confidence", 70),
                    "source_url": top_practice["url"],
                    "action_items": [
                        "Review source code structure",
                        "Analyze architectural decisions",
                        "Adapt patterns to your use case"
                    ]
                })

            # Depth-specific recommendations
            if depth in ["advanced", "expert"] and insights.get("detailed_analysis"):
                analysis = insights["detailed_analysis"]
                recommendations.append({
                    "category": "Research Quality Assessment",
                    "recommendation": f"Research quality is {'high' if analysis['average_confidence'] > 70 else 'moderate'} with {analysis['total_sources_analyzed']} sources analyzed",
                    "confidence": min(100, int(analysis['average_confidence'])),
                    "action_items": [
                        "Validate findings with additional sources",
                        "Cross-reference implementation examples",
                        "Consider reaching out to maintainers for guidance"
                    ]
                })

        except Exception as e:
            recommendations.append({
                "category": "Error",
                "recommendation": f"Error generating recommendations: {str(e)}",
                "confidence": 0
            })

        return recommendations

    def _calculate_confidence(self, sources: Dict[str, Any]) -> int:
        """Calculate overall confidence based on source quality."""
        try:
            confidences = []
            for source_data in sources.values():
                if isinstance(source_data, dict):
                    if "search_confidence" in source_data:
                        confidences.append(source_data["search_confidence"])
                    if "data" in source_data:
                        for item in source_data["data"]:
                            if "confidence_score" in item:
                                confidences.append(item["confidence_score"])
            
            if not confidences:
                return 50
                
            return int(sum(confidences) / len(confidences))
        except Exception:
            return 50