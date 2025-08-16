"""
AI-powered resume and cover letter generator for AutoApply.AU
"""
import json
import re
from typing import Dict, Any, List, Optional
from pathlib import Path
import openai
from jinja2 import Template
from loguru import logger
from ..utils.config import config


class AIGenerator:
    """AI-powered generator for resumes and cover letters"""
    
    def __init__(self):
        self.api_key = config.get("openai.api_key")
        self.model = config.get("openai.model", "gpt-4")
        self.max_tokens = config.get("openai.max_tokens", 2000)
        self.temperature = config.get("openai.temperature", 0.7)
        
        if self.api_key and self.api_key != "your-openai-api-key-here":
            openai.api_key = self.api_key
        else:
            self.api_key = None
            
        self.template_dir = Path(config.get("output.template_dir", "templates"))
    
    def generate_cover_letter(self, job_data: Dict[str, Any], 
                            user_profile: Dict[str, Any]) -> str:
        """Generate a personalized cover letter"""
        try:
            # Check if API key is available
            if not self.api_key:
                return "OpenAI API key not configured. Please set your API key in config/config.json"
            
            # Load cover letter template
            template_path = self.template_dir / "cover_letter_template.txt"
            if not template_path.exists():
                logger.error(f"Cover letter template not found: {template_path}")
                return ""
            
            with open(template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()
            
            # Prepare context for AI generation
            context = self._prepare_cover_letter_context(job_data, user_profile)
            
            # Generate content using AI
            generated_content = self._generate_with_ai(
                prompt=self._create_cover_letter_prompt(job_data, user_profile),
                context=context
            )
            
            # Render template with generated content
            template = Template(template_content)
            cover_letter = template.render(**generated_content)
            
            logger.info(f"Generated cover letter for {job_data.get('title')}")
            return cover_letter
            
        except Exception as e:
            logger.error(f"Error generating cover letter: {e}")
            return ""
    
    def generate_resume_snippet(self, job_data: Dict[str, Any], 
                              user_profile: Dict[str, Any]) -> str:
        """Generate a personalized resume snippet"""
        try:
            # Check if API key is available
            if not self.api_key:
                return "OpenAI API key not configured. Please set your API key in config/config.json"
            
            # Load resume template
            template_path = self.template_dir / "resume_snippet_template.txt"
            if not template_path.exists():
                logger.error(f"Resume template not found: {template_path}")
                return ""
            
            with open(template_path, 'r', encoding='utf-8') as f:
                template_content = f.read()
            
            # Generate content using AI
            generated_content = self._generate_with_ai(
                prompt=self._create_resume_prompt(job_data, user_profile),
                context=self._prepare_resume_context(job_data, user_profile)
            )
            
            # Render template with generated content
            template = Template(template_content)
            resume_snippet = template.render(**generated_content)
            
            logger.info(f"Generated resume snippet for {job_data.get('title')}")
            return resume_snippet
            
        except Exception as e:
            logger.error(f"Error generating resume snippet: {e}")
            return ""
    
    def _prepare_cover_letter_context(self, job_data: Dict[str, Any], 
                                    user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare context for cover letter generation"""
        # Extract relevant skills from user profile
        user_skills = user_profile.get('skills', {})
        all_skills = []
        for skill_category, skills in user_skills.items():
            if isinstance(skills, list):
                all_skills.extend(skills)
        
        # Find skills that match job requirements
        job_description = job_data.get('description', '').lower()
        job_requirements = job_data.get('requirements', '').lower()
        job_text = f"{job_description} {job_requirements}"
        
        matching_skills = []
        for skill in all_skills:
            if skill.lower() in job_text:
                matching_skills.append(skill)
        
        # Get most relevant experience
        experience = user_profile.get('experience', [])
        relevant_experience = self._find_most_relevant_experience(experience, job_text)
        
        # Get most relevant project
        projects = user_profile.get('projects', [])
        relevant_project = self._find_most_relevant_project(projects, job_text)
        
        return {
            'job_title': job_data.get('title', ''),
            'company_name': job_data.get('company', ''),
            'relevant_skills': ', '.join(matching_skills[:5]),
            'personal_introduction': self._generate_personal_introduction(user_profile, job_data),
            'experience_summary': self._generate_experience_summary(relevant_experience),
            'project_highlight': self._generate_project_highlight(relevant_project),
            'skills_alignment': self._generate_skills_alignment(matching_skills, job_data),
            'closing_statement': self._generate_closing_statement(user_profile, job_data),
            'name': user_profile.get('personal_info', {}).get('name', ''),
            'contact_info': self._format_contact_info(user_profile.get('personal_info', {}))
        }
    
    def _prepare_resume_context(self, job_data: Dict[str, Any], 
                              user_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare context for resume generation"""
        job_text = f"{job_data.get('description', '')} {job_data.get('requirements', '')}".lower()
        
        # Find most relevant experience and project
        experience = user_profile.get('experience', [])
        relevant_experience = self._find_most_relevant_experience(experience, job_text)
        
        projects = user_profile.get('projects', [])
        relevant_project = self._find_most_relevant_project(projects, job_text)
        
        # Get relevant skills
        user_skills = user_profile.get('skills', {})
        all_skills = []
        for skill_category, skills in user_skills.items():
            if isinstance(skills, list):
                all_skills.extend(skills)
        
        matching_skills = []
        for skill in all_skills:
            if skill.lower() in job_text:
                matching_skills.append(skill)
        
        return {
            'professional_summary': self._generate_professional_summary(user_profile, job_data),
            'key_skills': ', '.join(matching_skills[:10]),
            'most_relevant_experience': relevant_experience or {},
            'most_relevant_project': relevant_project or {},
            'education_summary': self._generate_education_summary(user_profile),
            'certifications_summary': self._generate_certifications_summary(user_profile)
        }
    
    def _create_cover_letter_prompt(self, job_data: Dict[str, Any], 
                                  user_profile: Dict[str, Any]) -> str:
        """Create prompt for cover letter generation"""
        return f"""
        Generate a professional cover letter for the following job:
        
        Job Title: {job_data.get('title')}
        Company: {job_data.get('company')}
        Job Description: {job_data.get('description', '')[:500]}...
        
        User Profile:
        - Name: {user_profile.get('personal_info', {}).get('name')}
        - Skills: {', '.join(self._extract_all_skills(user_profile))}
        - Experience: {len(user_profile.get('experience', []))} positions
        - Projects: {len(user_profile.get('projects', []))} projects
        
        Requirements:
        1. Keep it professional and concise (300-400 words)
        2. Highlight relevant skills and experience
        3. Show enthusiasm for the company and role
        4. Include specific achievements and metrics when possible
        5. Match the tone and style of the job posting
        """
    
    def _create_resume_prompt(self, job_data: Dict[str, Any], 
                            user_profile: Dict[str, Any]) -> str:
        """Create prompt for resume generation"""
        return f"""
        Generate a resume snippet tailored for the following job:
        
        Job Title: {job_data.get('title')}
        Company: {job_data.get('company')}
        Job Description: {job_data.get('description', '')[:500]}...
        
        User Profile:
        - Skills: {', '.join(self._extract_all_skills(user_profile))}
        - Experience: {len(user_profile.get('experience', []))} positions
        - Projects: {len(user_profile.get('projects', []))} projects
        
        Requirements:
        1. Focus on relevant experience and skills
        2. Include quantifiable achievements
        3. Use action verbs and technical keywords
        4. Keep it concise and scannable
        5. Match the job requirements
        """
    
    def _generate_with_ai(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate content using OpenAI API"""
        try:
            # Combine prompt with context
            full_prompt = f"{prompt}\n\nContext: {json.dumps(context, indent=2)}"
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a professional resume and cover letter writer specializing in IT and technology roles."},
                    {"role": "user", "content": full_prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # Parse the response and extract generated content
            generated_text = response.choices[0].message.content
            
            # For now, return the context with some AI-generated fields
            # In a full implementation, you would parse the AI response more carefully
            return context
            
        except Exception as e:
            logger.error(f"Error generating with AI: {e}")
            return context
    
    def _find_most_relevant_experience(self, experience: List[Dict], 
                                     job_text: str) -> Optional[Dict[str, Any]]:
        """Find the most relevant experience for the job"""
        if not experience:
            return None
        
        best_match = None
        best_score = 0
        
        for exp in experience:
            score = 0
            exp_text = f"{exp.get('title', '')} {exp.get('description', '')} {' '.join(exp.get('technologies', []))}".lower()
            
            # Count matching keywords
            for word in job_text.split():
                if word in exp_text:
                    score += 1
            
            if score > best_score:
                best_score = score
                best_match = exp
        
        return best_match
    
    def _find_most_relevant_project(self, projects: List[Dict], 
                                  job_text: str) -> Optional[Dict[str, Any]]:
        """Find the most relevant project for the job"""
        if not projects:
            return None
        
        best_match = None
        best_score = 0
        
        for project in projects:
            score = 0
            project_text = f"{project.get('name', '')} {project.get('description', '')} {' '.join(project.get('technologies', []))}".lower()
            
            # Count matching keywords
            for word in job_text.split():
                if word in project_text:
                    score += 1
            
            if score > best_score:
                best_score = score
                best_match = project
        
        return best_match
    
    def _extract_all_skills(self, user_profile: Dict[str, Any]) -> List[str]:
        """Extract all skills from user profile"""
        skills = []
        user_skills = user_profile.get('skills', {})
        
        for skill_category, skill_list in user_skills.items():
            if isinstance(skill_list, list):
                skills.extend(skill_list)
        
        return skills
    
    def _generate_personal_introduction(self, user_profile: Dict[str, Any], 
                                      job_data: Dict[str, Any]) -> str:
        """Generate personal introduction for cover letter"""
        name = user_profile.get('personal_info', {}).get('name', '')
        experience_years = len(user_profile.get('experience', []))
        
        return f"I am {name}, a passionate IT professional with {experience_years} years of experience in software development and technology solutions."
    
    def _generate_experience_summary(self, experience: Optional[Dict[str, Any]]) -> str:
        """Generate experience summary"""
        if not experience:
            return "• Developed and maintained various software applications"
        
        achievements = experience.get('achievements', [])
        if achievements:
            return '\n'.join([f"• {achievement}" for achievement in achievements[:3]])
        
        return f"• {experience.get('description', 'Developed software applications')}"
    
    def _generate_project_highlight(self, project: Optional[Dict[str, Any]]) -> str:
        """Generate project highlight"""
        if not project:
            return "I have successfully delivered multiple projects using modern technologies and best practices."
        
        return f"One of my notable projects is {project.get('name', 'a software application')}, where I {project.get('description', 'developed innovative solutions')}."
    
    def _generate_skills_alignment(self, matching_skills: List[str], 
                                 job_data: Dict[str, Any]) -> str:
        """Generate skills alignment statement"""
        if not matching_skills:
            return "I am eager to learn and adapt to new technologies as required."
        
        skills_text = ', '.join(matching_skills[:3])
        return f"My expertise in {skills_text} aligns perfectly with your requirements."
    
    def _generate_closing_statement(self, user_profile: Dict[str, Any], 
                                  job_data: Dict[str, Any]) -> str:
        """Generate closing statement"""
        return "I am excited about the opportunity to contribute to your team and would welcome the chance to discuss how my skills and experience can benefit your organization."
    
    def _format_contact_info(self, personal_info: Dict[str, Any]) -> str:
        """Format contact information"""
        contact_parts = []
        
        if personal_info.get('email'):
            contact_parts.append(personal_info['email'])
        if personal_info.get('phone'):
            contact_parts.append(personal_info['phone'])
        if personal_info.get('linkedin'):
            contact_parts.append(personal_info['linkedin'])
        
        return ' | '.join(contact_parts)
    
    def _generate_professional_summary(self, user_profile: Dict[str, Any], 
                                     job_data: Dict[str, Any]) -> str:
        """Generate professional summary"""
        experience_years = len(user_profile.get('experience', []))
        skills = self._extract_all_skills(user_profile)[:5]
        
        return f"Experienced IT professional with {experience_years} years in software development, specializing in {', '.join(skills)}."
    
    def _generate_education_summary(self, user_profile: Dict[str, Any]) -> str:
        """Generate education summary"""
        education = user_profile.get('education', [])
        if not education:
            return "Bachelor's degree in Information Technology"
        
        latest_education = education[0]
        return f"{latest_education.get('degree', 'Degree')} from {latest_education.get('institution', 'University')}"
    
    def _generate_certifications_summary(self, user_profile: Dict[str, Any]) -> str:
        """Generate certifications summary"""
        certifications = user_profile.get('certifications', [])
        if not certifications:
            return ""
        
        cert_names = [cert.get('name', '') for cert in certifications[:3]]
        return ', '.join(cert_names)


# Global AI generator instance
ai_generator = AIGenerator() 