"""
User profile management for AutoApply.AU
"""
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from loguru import logger
from ..utils.config import config


class UserProfileManager:
    """Manager for user profile data"""
    
    def __init__(self, profile_path: Optional[str] = None):
        self.profile_path = Path(profile_path or "config/user_profile.json")
        self.profile = self._load_profile()
    
    def _load_profile(self) -> Dict[str, Any]:
        """Load user profile from JSON file"""
        try:
            if not self.profile_path.exists():
                logger.warning(f"User profile not found: {self.profile_path}")
                return self._get_default_profile()
            
            with open(self.profile_path, 'r', encoding='utf-8') as f:
                profile = json.load(f)
                logger.info(f"User profile loaded from {self.profile_path}")
                return profile
        except Exception as e:
            logger.error(f"Error loading user profile: {e}")
            return self._get_default_profile()
    
    def _get_default_profile(self) -> Dict[str, Any]:
        """Get default user profile structure"""
        return {
            "personal_info": {
                "name": "",
                "email": "",
                "phone": "",
                "location": "",
                "linkedin": ""
            },
            "education": [],
            "skills": {
                "programming_languages": [],
                "frameworks": [],
                "databases": [],
                "cloud_platforms": [],
                "tools": [],
                "soft_skills": []
            },
            "experience": [],
            "projects": [],
            "certifications": [],
            "languages": []
        }
    
    def save_profile(self) -> bool:
        """Save user profile to file"""
        try:
            self.profile_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.profile_path, 'w', encoding='utf-8') as f:
                json.dump(self.profile, f, indent=2, ensure_ascii=False)
            logger.info(f"User profile saved to {self.profile_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving user profile: {e}")
            return False
    
    def get_personal_info(self) -> Dict[str, str]:
        """Get personal information"""
        return self.profile.get("personal_info", {})
    
    def update_personal_info(self, info: Dict[str, str]) -> bool:
        """Update personal information"""
        try:
            self.profile["personal_info"].update(info)
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error updating personal info: {e}")
            return False
    
    def get_skills(self) -> Dict[str, List[str]]:
        """Get all skills"""
        return self.profile.get("skills", {})
    
    def add_skill(self, category: str, skill: str) -> bool:
        """Add a skill to a category"""
        try:
            if category not in self.profile["skills"]:
                self.profile["skills"][category] = []
            
            if skill not in self.profile["skills"][category]:
                self.profile["skills"][category].append(skill)
                return self.save_profile()
            return True
        except Exception as e:
            logger.error(f"Error adding skill: {e}")
            return False
    
    def remove_skill(self, category: str, skill: str) -> bool:
        """Remove a skill from a category"""
        try:
            if category in self.profile["skills"]:
                if skill in self.profile["skills"][category]:
                    self.profile["skills"][category].remove(skill)
                    return self.save_profile()
            return True
        except Exception as e:
            logger.error(f"Error removing skill: {e}")
            return False
    
    def get_experience(self) -> List[Dict[str, Any]]:
        """Get work experience"""
        return self.profile.get("experience", [])
    
    def add_experience(self, experience: Dict[str, Any]) -> bool:
        """Add work experience"""
        try:
            self.profile["experience"].append(experience)
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error adding experience: {e}")
            return False
    
    def update_experience(self, index: int, experience: Dict[str, Any]) -> bool:
        """Update work experience at index"""
        try:
            if 0 <= index < len(self.profile["experience"]):
                self.profile["experience"][index] = experience
                return self.save_profile()
            return False
        except Exception as e:
            logger.error(f"Error updating experience: {e}")
            return False
    
    def remove_experience(self, index: int) -> bool:
        """Remove work experience at index"""
        try:
            if 0 <= index < len(self.profile["experience"]):
                del self.profile["experience"][index]
                return self.save_profile()
            return False
        except Exception as e:
            logger.error(f"Error removing experience: {e}")
            return False
    
    def get_projects(self) -> List[Dict[str, Any]]:
        """Get projects"""
        return self.profile.get("projects", [])
    
    def add_project(self, project: Dict[str, Any]) -> bool:
        """Add a project"""
        try:
            self.profile["projects"].append(project)
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error adding project: {e}")
            return False
    
    def update_project(self, index: int, project: Dict[str, Any]) -> bool:
        """Update project at index"""
        try:
            if 0 <= index < len(self.profile["projects"]):
                self.profile["projects"][index] = project
                return self.save_profile()
            return False
        except Exception as e:
            logger.error(f"Error updating project: {e}")
            return False
    
    def remove_project(self, index: int) -> bool:
        """Remove project at index"""
        try:
            if 0 <= index < len(self.profile["projects"]):
                del self.profile["projects"][index]
                return self.save_profile()
            return False
        except Exception as e:
            logger.error(f"Error removing project: {e}")
            return False
    
    def get_education(self) -> List[Dict[str, Any]]:
        """Get education history"""
        return self.profile.get("education", [])
    
    def add_education(self, education: Dict[str, Any]) -> bool:
        """Add education"""
        try:
            self.profile["education"].append(education)
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error adding education: {e}")
            return False
    
    def get_certifications(self) -> List[Dict[str, Any]]:
        """Get certifications"""
        return self.profile.get("certifications", [])
    
    def add_certification(self, certification: Dict[str, Any]) -> bool:
        """Add certification"""
        try:
            self.profile["certifications"].append(certification)
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error adding certification: {e}")
            return False
    
    def get_languages(self) -> List[Dict[str, str]]:
        """Get languages"""
        return self.profile.get("languages", [])
    
    def add_language(self, language: str, proficiency: str) -> bool:
        """Add language"""
        try:
            self.profile["languages"].append({
                "language": language,
                "proficiency": proficiency
            })
            return self.save_profile()
        except Exception as e:
            logger.error(f"Error adding language: {e}")
            return False
    
    def get_all_skills(self) -> List[str]:
        """Get all skills as a flat list"""
        skills = []
        for category, skill_list in self.profile.get("skills", {}).items():
            if isinstance(skill_list, list):
                skills.extend(skill_list)
        return skills
    
    def find_matching_skills(self, job_text: str) -> List[str]:
        """Find skills that match job description"""
        all_skills = self.get_all_skills()
        matching_skills = []
        job_text_lower = job_text.lower()
        
        for skill in all_skills:
            if skill.lower() in job_text_lower:
                matching_skills.append(skill)
        
        return matching_skills
    
    def get_profile_summary(self) -> Dict[str, Any]:
        """Get a summary of the user profile"""
        return {
            "name": self.profile.get("personal_info", {}).get("name", "Not set"),
            "email": self.profile.get("personal_info", {}).get("email", "Not set"),
            "location": self.profile.get("personal_info", {}).get("location", "Not set"),
            "total_skills": len(self.get_all_skills()),
            "experience_count": len(self.profile.get("experience", [])),
            "project_count": len(self.profile.get("projects", [])),
            "education_count": len(self.profile.get("education", [])),
            "certification_count": len(self.profile.get("certifications", []))
        }
    
    def validate_profile(self) -> List[str]:
        """Validate profile and return list of issues"""
        issues = []
        
        # Check personal info
        personal_info = self.profile.get("personal_info", {})
        if not personal_info.get("name"):
            issues.append("Name is required")
        if not personal_info.get("email"):
            issues.append("Email is required")
        
        # Check if profile has any content
        if not self.get_all_skills():
            issues.append("No skills defined")
        if not self.get_experience():
            issues.append("No work experience defined")
        if not self.get_projects():
            issues.append("No projects defined")
        
        return issues


# Global user profile instance
user_profile = UserProfileManager() 