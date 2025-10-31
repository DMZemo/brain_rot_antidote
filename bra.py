"""
Brainrot Antidote - An Educational Shooting Game
Players answer trivia questions to create antidotes and shoot at Brainrot enemies.
"""

# pyinstaller --onefile --name "Brain Rot Antidote" --icon="brain.ico" --add-data "audio;audio" --add-data "questions.csv;." bra.py


import pygame
import sys
import csv
import random
import math
import os
import threading
import json
from typing import List, Tuple, Dict, Set


# Function to get the correct base path for resources
def get_resource_path(relative_path):
    """
    Get absolute path to resource, works for dev and for PyInstaller.
    When running as a PyInstaller bundle, resources are extracted to a temporary folder.
    """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        # If not running as PyInstaller bundle, use the script's directory
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(base_path, relative_path)


# Initialize Pygame
pygame.init()

# Try to initialize audio, but continue without it if not available
try:
    pygame.mixer.init()
    AUDIO_AVAILABLE = True
except:
    print("Warning: Audio not available on this system. Game will run without sound.")
    AUDIO_AVAILABLE = False

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 20, 60)
GREEN = (50, 205, 50)
BLUE = (30, 144, 255)
YELLOW = (255, 215, 0)
PURPLE = (138, 43, 226)
ORANGE = (255, 140, 0)
DARK_GRAY = (50, 50, 50)
LIGHT_GRAY = (200, 200, 200)
PINK = (255, 105, 180)
CYAN = (0, 255, 255)


# Subject abbreviations mapping
SUBJECT_ABBREVIATIONS = {
    'Art': 'Art',
    'Computer Science': 'Comp-Sci',
    'English Language Arts': 'ELA',
    'Math': 'Math',
    'Music': 'Music',
    'Science': 'Science',
    'Social Studies': 'Social Studies'
}

# Difficulty time limits (in seconds)
DIFFICULTY_TIMES = {
    'Easy': 15,
    'Medium': 20,
    'Hard': 30
}

DIFFICULTY_ANTIDOTES = {
    'Easy': 20,
    'Medium': 40,
    'Hard': 60
}

# Powerup settings
POWERUP_DURATION = 60  # seconds
POWERUP_MULTIPLIERS = {
    'Easy': 1,    # No powerup
    'Medium': 3,   # 3x bullets
    'Hard': 6    # 6x bullets
}


class AudioManager:
    """Manages all audio (music and sound effects)"""
    def __init__(self):
        self.sounds = {}
        self.music_loaded = False
        self.enabled = AUDIO_AVAILABLE
        if self.enabled:
            pygame.mixer.init()
            self.load_audio()
    
    def load_audio(self):
        """Load all audio files"""
        if not self.enabled:
            return
        
        try:
            # Load background music
            music_path = get_resource_path(os.path.join('audio', 'music', 'background.mp3'))
            if os.path.exists(music_path):
                pygame.mixer.music.load(music_path)
                pygame.mixer.music.set_volume(0.3)
                self.music_loaded = True
            
            # Load sound effects
            sfx_files = {
                'shoot': 'shoot.wav',
                'hit': 'hit.wav',
                'correct': 'correct.wav',
                'incorrect': 'incorrect.wav',
                'gameover': 'gameover.wav',
                'powerup': 'powerup.wav'
            }
            
            for name, filename in sfx_files.items():
                path = get_resource_path(os.path.join('audio', 'sfx', filename))
                if os.path.exists(path):
                    sound = pygame.mixer.Sound(path)
                    if name in ['shoot', 'hit']:
                        sound.set_volume(0.2)
                    elif name in ['correct', 'incorrect', 'powerup']:
                        sound.set_volume(0.5)
                    elif name == 'gameover':
                        sound.set_volume(0.6)
                    self.sounds[name] = sound
            
            print(f"Loaded {len(self.sounds)} sound effects")
        except Exception as e:
            print(f"Warning: Could not load audio: {e}")
    
    def play_music(self):
        """Start playing background music"""
        if not self.enabled or not self.music_loaded:
            return
        
        try:
            pygame.mixer.music.play(-1)
        except Exception as e:
            print(f"Warning: Could not play music: {e}")
    
    def stop_music(self):
        """Stop background music"""
        if not self.enabled:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
    
    def play_sound(self, sound_name: str):
        """Play a sound effect for 1 second, then fade out smoothly"""
        if not self.enabled or sound_name not in self.sounds:
            return
        
        try:
            sound = self.sounds[sound_name]
            channel = sound.play()
            if channel:
                # Fade out after 1s asynchronously (non-blocking)
                threading.Timer(0.01, lambda: channel.fadeout(1000)).start()
        except Exception as e:
            print(f"Warning: Could not play sound {sound_name}: {e}")


class Question:
    """Represents a trivia question"""
    def __init__(self, question: str, options: List[str], correct: str, difficulty: str, subject: str):
        self.question = question
        self.options = options
        self.correct = correct
        self.difficulty = difficulty
        self.subject = subject
        self.time_limit = DIFFICULTY_TIMES.get(difficulty, 10)
        self.antidotes_reward = DIFFICULTY_ANTIDOTES.get(difficulty, 3)


class QuestionManager:
    """Manages loading and selecting questions from CSV"""
    def __init__(self, csv_file: str):
        self.all_questions: List[Question] = []
        self.filtered_questions: List[Question] = []
        self.available_subjects: Set[str] = set()
        self.available_difficulties: Set[str] = set()
        self.selected_subjects: Set[str] = set()
        self.selected_difficulties: Set[str] = set()
        self.load_questions(csv_file)
    
    def load_questions(self, csv_file: str):
        """Load questions from CSV file"""
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    options = [row['option_a'], row['option_b'], row['option_c'], row['option_d']]
                    question = Question(
                        row['question'],
                        options,
                        row['correct_answer'],
                        row['difficulty'],
                        row['subject']
                    )
                    self.all_questions.append(question)
                    self.available_subjects.add(row['subject'])
                    self.available_difficulties.add(row['difficulty'])
            print(f"Loaded {len(self.all_questions)} questions")
            print(f"Available subjects: {sorted(self.available_subjects)}")
            print(f"Available difficulties: {sorted(self.available_difficulties)}")
            
            # By default, select all subjects and difficulties
            self.selected_subjects = self.available_subjects.copy()
            self.selected_difficulties = self.available_difficulties.copy()
            self.update_filtered_questions()
        except FileNotFoundError:
            print(f"Error: Could not find {csv_file}")
            sys.exit(1)
    
    def set_filters(self, subjects: Set[str], difficulties: Set[str]):
        """Set the active filters for questions"""
        self.selected_subjects = subjects
        self.selected_difficulties = difficulties
        self.update_filtered_questions()
    
    def update_filtered_questions(self):
        """Update the list of questions based on current filters"""
        self.filtered_questions = [
            q for q in self.all_questions
            if q.subject in self.selected_subjects and q.difficulty in self.selected_difficulties
        ]
        print(f"Filtered to {len(self.filtered_questions)} questions")
    
    def get_random_question(self) -> Question:
        """Get a random question from filtered list"""
        if not self.filtered_questions:
            print("Warning: No questions match current filters, using all questions")
            return random.choice(self.all_questions)
        return random.choice(self.filtered_questions)


class Player:
    """Player character"""
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
        self.width = 40
        self.height = 50
        self.speed = 5
        self.health = 100
        self.max_health = 100
        self.antidotes = 10
        self.max_antidotes = 100
        self.rect = pygame.Rect(x, y, self.width, self.height)
    
    def move(self, keys, screen_width: int, screen_height: int):
        """Move the player based on key input"""
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y += self.speed
        
        # Keep player on screen
        self.x = max(0, min(self.x, screen_width - self.width))
        self.y = max(0, min(self.y, screen_height - self.height))
        
        self.rect.x = self.x
        self.rect.y = self.y
    
    def draw(self, screen):
        """Draw the player"""
        # Body (gradient effect)
        pygame.draw.ellipse(screen, BLUE, (self.x, self.y + 20, self.width, self.height - 20))
        # Head
        pygame.draw.circle(screen, (100, 200, 255), (self.x + self.width // 2, self.y + 15), 15)
        # Eyes
        pygame.draw.circle(screen, WHITE, (self.x + self.width // 2 - 5, self.y + 12), 4)
        pygame.draw.circle(screen, WHITE, (self.x + self.width // 2 + 5, self.y + 12), 4)
        pygame.draw.circle(screen, BLACK, (self.x + self.width // 2 - 5, self.y + 12), 2)
        pygame.draw.circle(screen, BLACK, (self.x + self.width // 2 + 5, self.y + 12), 2)
        # Smile
        pygame.draw.arc(screen, BLACK, (self.x + self.width // 2 - 8, self.y + 10, 16, 12), 3.14, 6.28, 2)
    
    def take_damage(self, amount: int):
        """Player takes damage"""
        self.health -= amount
        self.health = max(0, self.health)
    
    def is_alive(self) -> bool:
        """Check if player is alive"""
        return self.health > 0


class Antidote:
    """Antidote projectile"""
    def __init__(self, x: int, y: int, target_x: int, target_y: int):
        self.x = x
        self.y = y
        self.radius = 8
        self.speed = 10
        
        # Calculate direction
        dx = target_x - x
        dy = target_y - y
        distance = math.sqrt(dx**2 + dy**2)
        if distance > 0:
            self.dx = (dx / distance) * self.speed
            self.dy = (dy / distance) * self.speed
        else:
            self.dx = 0
            self.dy = self.speed
        
        self.rect = pygame.Rect(x - self.radius, y - self.radius, self.radius * 2, self.radius * 2)
    
    def update(self):
        """Update antidote position"""
        self.x += self.dx
        self.y += self.dy
        self.rect.x = self.x - self.radius
        self.rect.y = self.y - self.radius
    
    def draw(self, screen):
        """Draw the antidote"""
        # Glowing effect
        pygame.draw.circle(screen, CYAN, (int(self.x), int(self.y)), self.radius + 2, 1)
        pygame.draw.circle(screen, GREEN, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), self.radius // 2)
    
    def is_off_screen(self, screen_width: int, screen_height: int) -> bool:
        """Check if antidote is off screen"""
        return (self.x < -20 or self.x > screen_width + 20 or 
                self.y < -20 or self.y > screen_height + 20)


class Enemy:
    """Brainrot enemy character"""
    def __init__(self, x: int, y: int, speed: float):
        self.x = x
        self.y = y
        self.width = 35
        self.height = 45
        self.speed = speed
        self.health = 1
        self.rect = pygame.Rect(x, y, self.width, self.height)
        self.color = random.choice([RED, PURPLE, ORANGE, PINK, YELLOW, BLACK, BLUE, GREEN])
    
    def move_towards_player(self, player_x: int, player_y: int):
        """Move enemy towards the player"""
        dx = player_x - self.x
        dy = player_y - self.y
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance > 0:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed
        
        self.rect.x = int(self.x)
        self.rect.y = int(self.y)
    
    def draw(self, screen):
        """Draw the enemy with spooky look"""
        # Body
        pygame.draw.ellipse(screen, self.color, (int(self.x), int(self.y) + 15, self.width, self.height - 15))
        # Head (distorted)
        pygame.draw.circle(screen, self.color, (int(self.x) + self.width // 2, int(self.y) + 12), 12)
        # Angry eyes
        pygame.draw.circle(screen, RED, (int(self.x) + self.width // 2 - 5, int(self.y) + 10), 3)
        pygame.draw.circle(screen, RED, (int(self.x) + self.width // 2 + 5, int(self.y) + 10), 3)
        # Menacing line
        pygame.draw.line(screen, BLACK, 
                        (int(self.x) + self.width // 2 - 6, int(self.y) + 18),
                        (int(self.x) + self.width // 2 + 6, int(self.y) + 18), 2)


class ParticleEffect:
    """Visual particle effect for hits/explosions"""
    def __init__(self, x: int, y: int, color: Tuple[int, int, int]):
        self.particles = []
        for _ in range(15):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 6)
            self.particles.append({
                'x': x,
                'y': y,
                'dx': math.cos(angle) * speed,
                'dy': math.sin(angle) * speed,
                'life': 30,
                'color': color
            })
    
    def update(self):
        """Update particle positions"""
        for particle in self.particles[:]:
            particle['x'] += particle['dx']
            particle['y'] += particle['dy']
            particle['life'] -= 1
            if particle['life'] <= 0:
                self.particles.remove(particle)
    
    def draw(self, screen):
        """Draw particles"""
        for particle in self.particles:
            alpha = particle['life'] / 30
            size = int(5 * alpha)
            if size > 0:
                pygame.draw.circle(screen, particle['color'], 
                                 (int(particle['x']), int(particle['y'])), size)
    
    def is_finished(self) -> bool:
        """Check if effect is finished"""
        return len(self.particles) == 0


class QuestionPopup:
    """Question popup interface"""
    def __init__(self, question: Question, screen_width: int, screen_height: int):
        self.question = question
        self.width = 700
        self.height = 700
        self.x = (screen_width - self.width) // 2
        self.y = (screen_height - self.height) // 2
        self.selected_option = None
        self.answered = False
        self.correct = False
        self.start_time = pygame.time.get_ticks()
        self.time_limit = question.time_limit
        
        # Create option buttons
        self.option_rects = []
        option_height = 60
        option_spacing = 20
        start_y = self.y + 200
        
        for i in range(4):
            rect = pygame.Rect(
                self.x + 50,
                start_y + i * (option_height + option_spacing),
                self.width - 100,
                option_height
            )
            self.option_rects.append(rect)
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle mouse click on options"""
        if self.answered:
            return False
        
        for i, rect in enumerate(self.option_rects):
            if rect.collidepoint(pos):
                option_letter = chr(65 + i)  # A, B, C, D
                self.selected_option = option_letter
                self.answered = True
                self.correct = (option_letter == self.question.correct)
                return True
        return False
    
    def get_time_remaining(self) -> float:
        """Get remaining time in seconds"""
        elapsed = (pygame.time.get_ticks() - self.start_time) / 1000
        remaining = self.time_limit - elapsed
        return max(0, remaining)
    
    def is_time_up(self) -> bool:
        """Check if time is up"""
        return self.get_time_remaining() <= 0
    
    def draw(self, screen, font_large, font_medium, font_small):
        """Draw the question popup"""
        # Semi-transparent background
        overlay = pygame.Surface((screen.get_width(), screen.get_height()))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        # Main popup box
        pygame.draw.rect(screen, WHITE, (self.x, self.y, self.width, self.height), border_radius=15)
        pygame.draw.rect(screen, BLUE, (self.x, self.y, self.width, self.height), 5, border_radius=15)
        
        # Header
        header_rect = pygame.Rect(self.x, self.y, self.width, 60)
        pygame.draw.rect(screen, BLUE, header_rect, border_radius=15)
        pygame.draw.rect(screen, BLUE, (self.x, self.y + 45, self.width, 15))
        
        header_text = font_medium.render("Answer to Create Antidotes!", True, WHITE)
        screen.blit(header_text, (self.x + (self.width - header_text.get_width()) // 2, self.y + 18))
        
        # Subject and difficulty
        info_text = font_small.render(f"{self.question.subject} - {self.question.difficulty}", True, DARK_GRAY)
        screen.blit(info_text, (self.x + 20, self.y + 70))
        
        # Timer
        time_remaining = self.get_time_remaining()
        timer_color = RED if time_remaining < 5 else GREEN if time_remaining > 10 else ORANGE
        timer_text = font_small.render(f"Time: {time_remaining:.1f}s", True, timer_color)
        screen.blit(timer_text, (self.x + self.width - 150, self.y + 70))
        
        # Question
        question_y = self.y + 110
        words = self.question.question.split()
        lines = []
        current_line = []
        
        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            if font_medium.size(test_line)[0] > self.width - 100:
                current_line.pop()
                lines.append(' '.join(current_line))
                current_line = [word]
        lines.append(' '.join(current_line))
        
        for i, line in enumerate(lines):
            q_text = font_medium.render(line, True, BLACK)
            screen.blit(q_text, (self.x + 50, question_y + i * 30))
        
        # Options
        option_letters = ['A', 'B', 'C', 'D']
        for i, (rect, option) in enumerate(zip(self.option_rects, self.question.options)):
            # Determine color
            if self.answered:
                option_letter = option_letters[i]
                if option_letter == self.question.correct:
                    color = GREEN
                elif option_letter == self.selected_option:
                    color = RED
                else:
                    color = LIGHT_GRAY
            else:
                color = LIGHT_GRAY
            
            # Draw option box
            pygame.draw.rect(screen, color, rect, border_radius=10)
            pygame.draw.rect(screen, DARK_GRAY, rect, 3, border_radius=10)
            
            # Draw option letter
            letter_text = font_medium.render(option_letters[i], True, BLACK)
            screen.blit(letter_text, (rect.x + 15, rect.y + 18))
            
            # Draw option text
            option_text = font_small.render(option, True, BLACK)
            screen.blit(option_text, (rect.x + 50, rect.y + 20))
        
        # Result message
        if self.answered:
            if self.correct:
                result_text = font_large.render("Correct! +Antidotes!", True, GREEN)
            else:
                result_text = font_large.render("Wrong Answer! Try Again!", True, RED)
            screen.blit(result_text, (self.x + (self.width - result_text.get_width()) // 2, 
                                     self.y + self.height - 50))
            
class QuestionManagerGUI:
    """Comprehensive GUI for managing questions - add, view, edit, delete"""
    def __init__(self, screen_width: int, screen_height: int):
        self.width = 950
        self.height = 680
        self.x = (screen_width - self.width) // 2
        self.y = (screen_height - self.height) // 2
        
        # Predefined options
        self.subject_options = self.load_unique_subjects_from_csv()
        self.difficulty_options = ["Easy", "Medium", "Hard"]
        self.correct_answer_options = ["A", "B", "C", "D"]
        
        # Mode: 'add' or 'manage'
        self.mode = 'add'
        
        # Input fields for adding/editing
        self.question_input = ""
        self.answer_a_input = ""
        self.answer_b_input = ""
        self.answer_c_input = ""
        self.answer_d_input = ""
        self.subject_selected = self.subject_options[0]
        self.difficulty_selected = self.difficulty_options[0]
        self.correct_answer_selected = self.correct_answer_options[0]
        
        self.active_field = None
        self.error_message = ""
        self.success_message = ""
        self.message_timer = 0
        
        # Dropdown states
        self.subject_dropdown_open = False
        self.difficulty_dropdown_open = False
        self.correct_answer_dropdown_open = False
        
        # Question list management
        self.all_questions = []
        self.filtered_questions = []
        self.scroll_offset = 0
        self.max_visible_questions = 7
        self.selected_question_index = None
        self.editing_index = None
        self.delete_confirm_index = None
        
        # Filtering
        self.filter_subjects = set(self.subject_options)  # All selected by default
        self.filter_difficulties = set(self.difficulty_options)  # All selected by default
        
        # Load questions from CSV
        self.load_questions()
        self.apply_filters()
        
        # Setup UI elements
        self.setup_ui()

    def load_unique_subjects_from_csv(self):
        """Dynamically load all unique subjects from the CSV file"""
        subjects = set()
        try:
            csv_path = get_resource_path('questions.csv')
            if os.path.exists(csv_path):
                with open(csv_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if 'subject' in row and row['subject']:
                            subjects.add(row['subject'].strip())
                print(f"Dynamically loaded {len(subjects)} unique subjects from CSV")
                return sorted(list(subjects))  # Return sorted list for consistent display
        except Exception as e:
            print(f"Error loading subjects from CSV: {e}")
        
        # Fallback to default subjects if loading fails
        return ["Art", "Computer Science", "English Language Arts", "Math", "Music", "Science", "Social Studies"]
    
    def setup_ui(self):
        """Setup UI element positions"""
        # Tab buttons
        tab_width = 200
        tab_height = 40
        tab_y = self.y + 10
        
        self.add_tab_rect = pygame.Rect(self.x + 20, tab_y, tab_width, tab_height)
        self.manage_tab_rect = pygame.Rect(self.x + 240, tab_y, tab_width, tab_height)
        
        # Add mode fields - IMPROVED SPACING
        field_x = self.x + 30
        field_width = self.width - 60
        field_height = 35
        y_offset = self.y + 100  # Increased from 80 to give more space below title
        spacing = 55  # Increased from 50 for better visual separation
        
        self.fields = {
            'subject': pygame.Rect(field_x, y_offset, field_width // 2 - 10, field_height),
            'difficulty': pygame.Rect(field_x + field_width // 2 + 10, y_offset, field_width // 2 - 10, field_height),
            'question': pygame.Rect(field_x, y_offset + spacing, field_width, field_height * 2),
            'answer_a': pygame.Rect(field_x, y_offset + spacing * 3, field_width, field_height),
            'answer_b': pygame.Rect(field_x, y_offset + spacing * 4, field_width, field_height),
            'answer_c': pygame.Rect(field_x, y_offset + spacing * 5, field_width, field_height),
            'answer_d': pygame.Rect(field_x, y_offset + spacing * 6, field_width, field_height),
            'correct_answer': pygame.Rect(field_x, y_offset + spacing * 7, field_width // 2 - 10, field_height),
        }
        
        # Buttons
        button_width = 140
        button_height = 45
        button_y = self.y + self.height - 60
        
        self.save_button = pygame.Rect(
            self.x + self.width // 2 - button_width - 10,
            button_y, button_width, button_height
        )
        
        self.cancel_button = pygame.Rect(
            self.x + self.width // 2 + 10,
            button_y, button_width, button_height
        )
        
        # Manage mode UI - with space for filters (increased height for 2 rows of subjects)
        filter_bar_height = 125  # Increased from 90 to accommodate 2 rows of subjects
        self.question_list_rect = pygame.Rect(
            self.x + 20, self.y + 70 + filter_bar_height,
            self.width - 40, self.height - 150 - filter_bar_height
        )
        
        self.scroll_up_rect = pygame.Rect(
            self.x + self.width - 50, self.y + 70 + filter_bar_height, 30, 30
        )
        
        self.scroll_down_rect = pygame.Rect(
            self.x + self.width - 50, self.y + self.height - 110, 30, 30
        )
        
        # Filter buttons - subject filters (4 per row, allows for up to 8 subjects)
        filter_y = self.y + 70
        filter_button_width = 120
        filter_button_height = 30
        filter_spacing = 8
        
        self.subject_filter_rects = {}
        for i, subject in enumerate(self.subject_options):
            x_pos = self.x + 20 + (i % 4) * (filter_button_width + filter_spacing)
            y_pos = filter_y + (i // 4) * (filter_button_height + filter_spacing)
            self.subject_filter_rects[subject] = pygame.Rect(x_pos, y_pos, filter_button_width, filter_button_height)
        
        # Filter buttons - difficulty filters
        diff_filter_y = filter_y + 78
        self.difficulty_filter_rects = {}
        for i, difficulty in enumerate(self.difficulty_options):
            x_pos = self.x + 20 + i * (filter_button_width + filter_spacing)
            self.difficulty_filter_rects[difficulty] = pygame.Rect(x_pos, diff_filter_y, filter_button_width, filter_button_height)
        
        # Clear filters button
        self.clear_filters_rect = pygame.Rect(self.x + self.width - 160, diff_filter_y, 140, filter_button_height)
    
    def load_questions(self):
        """Load all questions from CSV"""
        self.all_questions = []
        try:
            csv_path = get_resource_path('questions.csv')
            if os.path.exists(csv_path):
                with open(csv_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        self.all_questions.append({
                            'subject': row.get('subject', ''),
                            'difficulty': row.get('difficulty', ''),
                            'question': row.get('question', ''),
                            'option_a': row.get('option_a', ''),
                            'option_b': row.get('option_b', ''),
                            'option_c': row.get('option_c', ''),
                            'option_d': row.get('option_d', ''),
                            'correct_answer': row.get('correct_answer', '')
                        })
                print(f"Loaded {len(self.all_questions)} questions for management")
        except Exception as e:
            print(f"Error loading questions: {e}")
    
    def apply_filters(self):
        """Apply current filters to question list"""
        self.filtered_questions = [
            q for q in self.all_questions
            if q['subject'] in self.filter_subjects and q['difficulty'] in self.filter_difficulties
        ]
        # Reset scroll when filters change
        self.scroll_offset = 0
        print(f"Filtered to {len(self.filtered_questions)} questions (from {len(self.all_questions)} total)")
    
    def toggle_subject_filter(self, subject: str):
        """Toggle a subject filter on/off"""
        if subject in self.filter_subjects:
            self.filter_subjects.discard(subject)
        else:
            self.filter_subjects.add(subject)
        
        # Ensure at least one filter is active
        if not self.filter_subjects:
            self.filter_subjects.add(subject)
        
        self.apply_filters()
    
    def toggle_difficulty_filter(self, difficulty: str):
        """Toggle a difficulty filter on/off"""
        if difficulty in self.filter_difficulties:
            self.filter_difficulties.discard(difficulty)
        else:
            self.filter_difficulties.add(difficulty)
        
        # Ensure at least one filter is active
        if not self.filter_difficulties:
            self.filter_difficulties.add(difficulty)
        
        self.apply_filters()
    
    def clear_all_filters(self):
        """Clear all filters (show all questions)"""
        self.filter_subjects = set(self.subject_options)
        self.filter_difficulties = set(self.difficulty_options)
        self.apply_filters()
    
    def save_all_questions(self):
        """Save all questions back to CSV"""
        try:
            csv_path = get_resource_path('questions.csv')
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                fieldnames = ['subject', 'difficulty', 'question', 'option_a', 
                             'option_b', 'option_c', 'option_d', 'correct_answer']
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for q in self.all_questions:
                    writer.writerow(q)
            self.apply_filters()  # Update filtered list after saving
            return True
        except Exception as e:
            self.error_message = f"Error saving: {str(e)}"
            return False
    
    def clear_form(self):
        """Clear all input fields"""
        self.question_input = ""
        self.answer_a_input = ""
        self.answer_b_input = ""
        self.answer_c_input = ""
        self.answer_d_input = ""
        self.subject_selected = self.subject_options[0]
        self.difficulty_selected = self.difficulty_options[0]
        self.correct_answer_selected = self.correct_answer_options[0]
        self.active_field = None
        self.editing_index = None
    
    def validate_and_save(self) -> bool:
        """Validate inputs and save to CSV. Returns True if successful."""
        # Validate all fields are filled
        if not self.question_input.strip():
            self.error_message = "Question is required!"
            self.message_timer = 120
            return False
        if not self.answer_a_input.strip():
            self.error_message = "Answer A is required!"
            self.message_timer = 120
            return False
        if not self.answer_b_input.strip():
            self.error_message = "Answer B is required!"
            self.message_timer = 120
            return False
        if not self.answer_c_input.strip():
            self.error_message = "Answer C is required!"
            self.message_timer = 120
            return False
        if not self.answer_d_input.strip():
            self.error_message = "Answer D is required!"
            self.message_timer = 120
            return False
        
        # Create question dict
        new_question = {
            'subject': self.subject_selected,
            'difficulty': self.difficulty_selected,
            'question': self.question_input.strip(),
            'option_a': self.answer_a_input.strip(),
            'option_b': self.answer_b_input.strip(),
            'option_c': self.answer_c_input.strip(),
            'option_d': self.answer_d_input.strip(),
            'correct_answer': self.correct_answer_selected
        }
        
        # If editing, update existing question
        if self.editing_index is not None:
            self.all_questions[self.editing_index] = new_question
            self.success_message = "Question updated successfully!"
        else:
            # Add new question
            self.all_questions.append(new_question)
            self.success_message = "Question added successfully!"
        
        # Save to CSV
        if self.save_all_questions():
            self.message_timer = 120
            self.clear_form()
            return True
        else:
            return False
    
    def load_question_for_edit(self, index: int):
        """Load a question into the form for editing"""
        # index refers to filtered_questions, need to find it in all_questions
        if 0 <= index < len(self.filtered_questions):
            q = self.filtered_questions[index]
            self.question_input = q['question']
            self.answer_a_input = q['option_a']
            self.answer_b_input = q['option_b']
            self.answer_c_input = q['option_c']
            self.answer_d_input = q['option_d']
            self.subject_selected = q['subject']
            self.difficulty_selected = q['difficulty']
            self.correct_answer_selected = q['correct_answer']
            # Find index in all_questions
            try:
                self.editing_index = self.all_questions.index(q)
                self.mode = 'add'
            except ValueError:
                self.error_message = "Error: Question not found"
                self.message_timer = 120
    
    def delete_question(self, index: int):
        """Delete a question from filtered list"""
        # index refers to filtered_questions, need to find it in all_questions
        if 0 <= index < len(self.filtered_questions):
            question_to_delete = self.filtered_questions[index]
            # Find and remove from all_questions
            try:
                self.all_questions.remove(question_to_delete)
                if self.save_all_questions():
                    self.success_message = "Question deleted successfully!"
                    self.message_timer = 120
                    self.delete_confirm_index = None
                    # Adjust scroll if needed
                    if self.scroll_offset > 0 and self.scroll_offset >= len(self.filtered_questions):
                        self.scroll_offset = max(0, len(self.filtered_questions) - self.max_visible_questions)
            except ValueError:
                self.error_message = "Error: Question not found"
                self.message_timer = 120
    
    def handle_click(self, pos: Tuple[int, int]) -> str:
        """Handle mouse click. Returns action: 'close' or None"""
        # Check tab buttons
        if self.add_tab_rect.collidepoint(pos):
            self.mode = 'add'
            self.clear_form()
            return None
        elif self.manage_tab_rect.collidepoint(pos):
            self.mode = 'manage'
            self.load_questions()
            return None
        
        if self.mode == 'add':
            return self.handle_add_mode_click(pos)
        else:
            return self.handle_manage_mode_click(pos)
    
    def handle_add_mode_click(self, pos: Tuple[int, int]) -> str:
        """Handle clicks in add mode - FIXED: Dropdown interactions now take priority"""
        # Check buttons
        if self.save_button.collidepoint(pos):
            if self.validate_and_save():
                if self.editing_index is None:
                    # Stay in add mode for adding more questions
                    return None
                else:
                    # Switch to manage mode after editing
                    self.mode = 'manage'
                    self.load_questions()
                    return None
            return None
        elif self.cancel_button.collidepoint(pos):
            if self.editing_index is not None:
                # Cancel editing, go back to manage mode
                self.clear_form()
                self.mode = 'manage'
                return None
            return 'close'
        
        # PRIORITY 1: Check dropdown options (if any dropdown is open)
        # This MUST be checked before text input fields to prevent overriding
        if self.subject_dropdown_open:
            for i, option in enumerate(self.subject_options):
                option_rect = pygame.Rect(
                    self.fields['subject'].x,
                    self.fields['subject'].y + self.fields['subject'].height + i * 30,
                    self.fields['subject'].width, 30
                )
                if option_rect.collidepoint(pos):
                    self.subject_selected = option
                    self.subject_dropdown_open = False
                    return None
        
        if self.difficulty_dropdown_open:
            for i, option in enumerate(self.difficulty_options):
                option_rect = pygame.Rect(
                    self.fields['difficulty'].x,
                    self.fields['difficulty'].y + self.fields['difficulty'].height + i * 30,
                    self.fields['difficulty'].width, 30
                )
                if option_rect.collidepoint(pos):
                    self.difficulty_selected = option
                    self.difficulty_dropdown_open = False
                    return None
        
        if self.correct_answer_dropdown_open:
            for i, option in enumerate(self.correct_answer_options):
                option_rect = pygame.Rect(
                    self.fields['correct_answer'].x,
                    self.fields['correct_answer'].y + self.fields['correct_answer'].height + i * 30,
                    self.fields['correct_answer'].width, 30
                )
                if option_rect.collidepoint(pos):
                    self.correct_answer_selected = option
                    self.correct_answer_dropdown_open = False
                    return None
        
        # PRIORITY 2: Check dropdown field headers (to toggle open/close)
        if self.fields['subject'].collidepoint(pos):
            self.subject_dropdown_open = not self.subject_dropdown_open
            self.difficulty_dropdown_open = False
            self.correct_answer_dropdown_open = False
            self.active_field = None
            return None
        elif self.fields['difficulty'].collidepoint(pos):
            self.difficulty_dropdown_open = not self.difficulty_dropdown_open
            self.subject_dropdown_open = False
            self.correct_answer_dropdown_open = False
            self.active_field = None
            return None
        elif self.fields['correct_answer'].collidepoint(pos):
            self.correct_answer_dropdown_open = not self.correct_answer_dropdown_open
            self.subject_dropdown_open = False
            self.difficulty_dropdown_open = False
            self.active_field = None
            return None
        
        # PRIORITY 3: Check text input fields
        for field_name, field_rect in self.fields.items():
            if field_name not in ['subject', 'difficulty', 'correct_answer']:
                if field_rect.collidepoint(pos):
                    self.active_field = field_name
                    self.subject_dropdown_open = False
                    self.difficulty_dropdown_open = False
                    self.correct_answer_dropdown_open = False
                    return None
        
        # PRIORITY 4: Close dropdowns if clicked elsewhere
        self.subject_dropdown_open = False
        self.difficulty_dropdown_open = False
        self.correct_answer_dropdown_open = False
        self.active_field = None
        return None
    
    def handle_manage_mode_click(self, pos: Tuple[int, int]) -> str:
        """Handle clicks in manage mode"""
        # Check close button
        if self.cancel_button.collidepoint(pos):
            return 'close'
        
        # Check filter buttons - subjects
        for subject, rect in self.subject_filter_rects.items():
            if rect.collidepoint(pos):
                self.toggle_subject_filter(subject)
                return None
        
        # Check filter buttons - difficulties
        for difficulty, rect in self.difficulty_filter_rects.items():
            if rect.collidepoint(pos):
                self.toggle_difficulty_filter(difficulty)
                return None
        
        # Check clear filters button
        if self.clear_filters_rect.collidepoint(pos):
            self.clear_all_filters()
            return None
        
        # Check scroll buttons
        if self.scroll_up_rect.collidepoint(pos):
            self.scroll_offset = max(0, self.scroll_offset - 1)
            return None
        elif self.scroll_down_rect.collidepoint(pos):
            max_scroll = max(0, len(self.filtered_questions) - self.max_visible_questions)
            self.scroll_offset = min(max_scroll, self.scroll_offset + 1)
            return None
        
        # Check delete confirmation dialog
        if self.delete_confirm_index is not None:
            # Check yes/no buttons
            confirm_rect = pygame.Rect(self.x + self.width // 2 - 120, self.y + self.height // 2 + 20, 100, 40)
            cancel_rect = pygame.Rect(self.x + self.width // 2 + 20, self.y + self.height // 2 + 20, 100, 40)
            
            if confirm_rect.collidepoint(pos):
                self.delete_question(self.delete_confirm_index)
                return None
            elif cancel_rect.collidepoint(pos):
                self.delete_confirm_index = None
                return None
        
        # Check question items
        item_height = 60
        list_start_y = self.question_list_rect.y + 5
        
        for i in range(self.max_visible_questions):
            q_index = self.scroll_offset + i
            if q_index >= len(self.filtered_questions):
                break
            
            item_y = list_start_y + i * (item_height + 5)
            item_rect = pygame.Rect(self.question_list_rect.x + 5, item_y, 
                                    self.question_list_rect.width - 10, item_height)
            
            if item_rect.collidepoint(pos):
                # Check edit button
                edit_btn_rect = pygame.Rect(item_rect.right - 140, item_y + 15, 60, 30)
                delete_btn_rect = pygame.Rect(item_rect.right - 70, item_y + 15, 60, 30)
                
                if edit_btn_rect.collidepoint(pos):
                    self.load_question_for_edit(q_index)
                    return None
                elif delete_btn_rect.collidepoint(pos):
                    self.delete_confirm_index = q_index
                    return None
        
        return None
    
    def handle_keypress(self, event):
        """Handle keyboard input"""
        if self.active_field is None or self.mode != 'add':
            return
        
        if event.key == pygame.K_BACKSPACE:
            if self.active_field == 'question':
                self.question_input = self.question_input[:-1]
            elif self.active_field == 'answer_a':
                self.answer_a_input = self.answer_a_input[:-1]
            elif self.active_field == 'answer_b':
                self.answer_b_input = self.answer_b_input[:-1]
            elif self.active_field == 'answer_c':
                self.answer_c_input = self.answer_c_input[:-1]
            elif self.active_field == 'answer_d':
                self.answer_d_input = self.answer_d_input[:-1]
        elif event.key == pygame.K_RETURN or event.key == pygame.K_TAB:
            # Move to next field
            field_order = ['question', 'answer_a', 'answer_b', 'answer_c', 'answer_d']
            if self.active_field in field_order:
                current_index = field_order.index(self.active_field)
                if current_index < len(field_order) - 1:
                    self.active_field = field_order[current_index + 1]
        else:
            # Add character
            char = event.unicode
            if char and char.isprintable():
                if self.active_field == 'question':
                    self.question_input += char
                elif self.active_field == 'answer_a':
                    self.answer_a_input += char
                elif self.active_field == 'answer_b':
                    self.answer_b_input += char
                elif self.active_field == 'answer_c':
                    self.answer_c_input += char
                elif self.active_field == 'answer_d':
                    self.answer_d_input += char
    
    def handle_scroll(self, direction: int):
        """Handle mouse wheel scrolling"""
        if self.mode == 'manage':
            if direction > 0:  # Scroll up
                self.scroll_offset = max(0, self.scroll_offset - 1)
            else:  # Scroll down
                max_scroll = max(0, len(self.filtered_questions) - self.max_visible_questions)
                self.scroll_offset = min(max_scroll, self.scroll_offset + 1)
    
    def update(self):
        """Update timers and states"""
        if self.message_timer > 0:
            self.message_timer -= 1
            if self.message_timer == 0:
                self.error_message = ""
                self.success_message = ""
    
    def draw(self, screen, font_large, font_medium, font_small):
        """Draw the question manager GUI"""
        # Update messages
        self.update()
        
        # Semi-transparent background
        overlay = pygame.Surface((screen.get_width(), screen.get_height()))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        # Main box
        pygame.draw.rect(screen, WHITE, (self.x, self.y, self.width, self.height), border_radius=15)
        pygame.draw.rect(screen, PURPLE, (self.x, self.y, self.width, self.height), 5, border_radius=15)
        
        # Draw tabs
        mouse_pos = pygame.mouse.get_pos()
        
        add_tab_color = PURPLE if self.mode == 'add' else LIGHT_GRAY
        pygame.draw.rect(screen, add_tab_color, self.add_tab_rect, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.add_tab_rect, 2, border_radius=10)
        add_tab_text = font_small.render("Add Question", True, WHITE if self.mode == 'add' else BLACK)
        screen.blit(add_tab_text, (self.add_tab_rect.x + (self.add_tab_rect.width - add_tab_text.get_width()) // 2,
                                   self.add_tab_rect.y + 10))
        
        manage_tab_color = PURPLE if self.mode == 'manage' else LIGHT_GRAY
        pygame.draw.rect(screen, manage_tab_color, self.manage_tab_rect, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.manage_tab_rect, 2, border_radius=10)
        manage_tab_text = font_small.render(f"Manage Questions ({len(self.all_questions)})", True, 
                                           WHITE if self.mode == 'manage' else BLACK)
        screen.blit(manage_tab_text, (self.manage_tab_rect.x + (self.manage_tab_rect.width - manage_tab_text.get_width()) // 2,
                                     self.manage_tab_rect.y + 10))
        
        # Draw mode-specific content
        if self.mode == 'add':
            self.draw_add_mode(screen, font_large, font_medium, font_small, mouse_pos)
        else:
            self.draw_manage_mode(screen, font_large, font_medium, font_small, mouse_pos)
    
    def draw_add_mode(self, screen, font_large, font_medium, font_small, mouse_pos):
        """Draw add/edit question interface"""
        # Title
        title = "Edit Question" if self.editing_index is not None else "Add New Question"
        title_text = font_medium.render(title, True, PURPLE)
        screen.blit(title_text, (self.x + 30, self.y + 65))
        
        # Draw input fields
        labels = {
            'subject': "Subject:",
            'difficulty': "Difficulty:",
            'question': "Question:",
            'answer_a': "Option A:",
            'answer_b': "Option B:",
            'answer_c': "Option C:",
            'answer_d': "Option D:",
            'correct_answer': "Correct:"
        }
        
        for field_name, field_rect in self.fields.items():
            # Label - IMPROVED: More space above field to prevent clipping
            label_text = font_small.render(labels[field_name], True, BLACK)
            screen.blit(label_text, (field_rect.x, field_rect.y - 22))
            
            # Field box
            is_active = (self.active_field == field_name)
            is_dropdown = field_name in ['subject', 'difficulty', 'correct_answer']
            
            if is_dropdown:
                field_color = CYAN if field_rect.collidepoint(mouse_pos) else WHITE
            else:
                field_color = CYAN if is_active else WHITE
            
            pygame.draw.rect(screen, field_color, field_rect, border_radius=5)
            pygame.draw.rect(screen, BLACK if is_active else DARK_GRAY, field_rect, 2, border_radius=5)
            
            # Field content
            if field_name == 'subject':
                content = self.subject_selected
                # Draw dropdown arrow
                arrow_text = font_small.render("▼", True, BLACK)
                screen.blit(arrow_text, (field_rect.right - 25, field_rect.y + 5))
            elif field_name == 'difficulty':
                content = self.difficulty_selected
                arrow_text = font_small.render("▼", True, BLACK)
                screen.blit(arrow_text, (field_rect.right - 25, field_rect.y + 5))
            elif field_name == 'correct_answer':
                content = self.correct_answer_selected
                arrow_text = font_small.render("▼", True, BLACK)
                screen.blit(arrow_text, (field_rect.right - 25, field_rect.y + 5))
            elif field_name == 'question':
                content = self.question_input
            elif field_name == 'answer_a':
                content = self.answer_a_input
            elif field_name == 'answer_b':
                content = self.answer_b_input
            elif field_name == 'answer_c':
                content = self.answer_c_input
            elif field_name == 'answer_d':
                content = self.answer_d_input
            
            # Render text with word wrap for question field
            if field_name == 'question':
                self.draw_wrapped_text(screen, content, field_rect, font_small, is_active)
            else:
                # Truncate if too long
                max_width = field_rect.width - 35 if is_dropdown else field_rect.width - 10
                display_content = content
                while font_small.size(display_content)[0] > max_width and len(display_content) > 0:
                    display_content = display_content[:-1]
                
                content_text = font_small.render(display_content, True, BLACK)
                screen.blit(content_text, (field_rect.x + 5, field_rect.y + (field_rect.height - content_text.get_height()) // 2))
        
        # Draw dropdown menus
        self.draw_dropdown(screen, font_small, 'subject', self.subject_dropdown_open, self.subject_options)
        self.draw_dropdown(screen, font_small, 'difficulty', self.difficulty_dropdown_open, self.difficulty_options)
        self.draw_dropdown(screen, font_small, 'correct_answer', self.correct_answer_dropdown_open, self.correct_answer_options)
        
        # Draw buttons
        save_label = "Update" if self.editing_index is not None else "Save"
        cancel_label = "Cancel" if self.editing_index is not None else "Close"
        
        is_save_hovered = self.save_button.collidepoint(mouse_pos)
        save_color = GREEN if not is_save_hovered else YELLOW
        pygame.draw.rect(screen, save_color, self.save_button, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.save_button, 3, border_radius=10)
        save_text = font_medium.render(save_label, True, WHITE if not is_save_hovered else BLACK)
        screen.blit(save_text, (self.save_button.x + (self.save_button.width - save_text.get_width()) // 2,
                                self.save_button.y + (self.save_button.height - save_text.get_height()) // 2))
        
        is_cancel_hovered = self.cancel_button.collidepoint(mouse_pos)
        cancel_color = RED if not is_cancel_hovered else YELLOW
        pygame.draw.rect(screen, cancel_color, self.cancel_button, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.cancel_button, 3, border_radius=10)
        cancel_text = font_medium.render(cancel_label, True, WHITE if not is_cancel_hovered else BLACK)
        screen.blit(cancel_text, (self.cancel_button.x + (self.cancel_button.width - cancel_text.get_width()) // 2,
                                  self.cancel_button.y + (self.cancel_button.height - cancel_text.get_height()) // 2))
        
        # Messages
        if self.error_message:
            error_text = font_small.render(self.error_message, True, RED)
            screen.blit(error_text, (self.x + (self.width - error_text.get_width()) // 2, self.y + self.height - 90))
        if self.success_message:
            success_text = font_small.render(self.success_message, True, GREEN)
            screen.blit(success_text, (self.x + (self.width - success_text.get_width()) // 2, self.y + self.height - 90))
    
    def draw_manage_mode(self, screen, font_large, font_medium, font_small, mouse_pos):
        """Draw question list management interface"""
        # Title
        title_text = font_small.render("Filter by Subject:", True, BLACK)
        screen.blit(title_text, (self.x + 20, self.y + 55))
        
        # Subject name abbreviations for better display
        subject_abbrev = {
            'Art': 'Art',
            'Computer Science': 'Comp Sci',
            'English Language Arts': 'ELA',
            'Math': 'Math',
            'Music': 'Music',
            'Science': 'Science',
            'Social Studies': 'Soc Studies'
        }
        
        # Draw subject filter buttons
        for subject, rect in self.subject_filter_rects.items():
            is_active = subject in self.filter_subjects
            is_hovered = rect.collidepoint(mouse_pos)
            
            # Button color based on state
            if is_active:
                btn_color = BLUE if not is_hovered else CYAN
                text_color = WHITE
                border_width = 3  # Thicker border when active
            else:
                btn_color = LIGHT_GRAY if not is_hovered else (220, 220, 220)
                text_color = DARK_GRAY
                border_width = 2  # Thinner border when inactive
            
            pygame.draw.rect(screen, btn_color, rect, border_radius=5)
            pygame.draw.rect(screen, BLACK, rect, border_width, border_radius=5)
            
            # Use abbreviation for display
            display_subject = subject_abbrev.get(subject, subject[:10])
            subject_text = font_small.render(display_subject, True, text_color)
            screen.blit(subject_text, (rect.x + (rect.width - subject_text.get_width()) // 2, rect.y + 7))
        
        # Difficulty filter label (moved down to accommodate 2 rows of subjects)
        diff_label = font_small.render("Filter by Difficulty:", True, BLACK)
        screen.blit(diff_label, (self.x + 20, self.y + 133))  # Changed from 115 to 133
        
        # Draw difficulty filter buttons with improved visual toggle
        for difficulty, rect in self.difficulty_filter_rects.items():
            is_active = difficulty in self.filter_difficulties
            is_hovered = rect.collidepoint(mouse_pos)
            
            # Button color based on difficulty and state
            if is_active:
                if difficulty == "Easy":
                    btn_color = GREEN if not is_hovered else (100, 255, 100)
                elif difficulty == "Medium":
                    btn_color = ORANGE if not is_hovered else (255, 200, 0)
                else:  # Hard
                    btn_color = RED if not is_hovered else (255, 100, 100)
                text_color = WHITE
                border_width = 3  # Thicker border when active
            else:
                btn_color = LIGHT_GRAY if not is_hovered else (220, 220, 220)
                text_color = DARK_GRAY
                border_width = 2  # Thinner border when inactive
            
            pygame.draw.rect(screen, btn_color, rect, border_radius=5)
            pygame.draw.rect(screen, BLACK, rect, border_width, border_radius=5)
            
            diff_text = font_small.render(difficulty, True, text_color)
            screen.blit(diff_text, (rect.x + (rect.width - diff_text.get_width()) // 2, rect.y + 7))
        
        # Clear filters button
        clear_hovered = self.clear_filters_rect.collidepoint(mouse_pos)
        clear_color = PURPLE if not clear_hovered else PINK
        pygame.draw.rect(screen, clear_color, self.clear_filters_rect, border_radius=5)
        pygame.draw.rect(screen, BLACK, self.clear_filters_rect, 2, border_radius=5)
        clear_text = font_small.render("Clear All Filters", True, WHITE)
        screen.blit(clear_text, (self.clear_filters_rect.x + (self.clear_filters_rect.width - clear_text.get_width()) // 2, 
                                 self.clear_filters_rect.y + 5))
        
        # Question count info
        info_text = font_small.render(
            f"Showing: {len(self.filtered_questions)} of {len(self.all_questions)} questions", 
            True, PURPLE
        )
        screen.blit(info_text, (self.x + self.width - 260, self.y + 55))
        
        # Draw question list background
        pygame.draw.rect(screen, (240, 240, 240), self.question_list_rect, border_radius=10)
        pygame.draw.rect(screen, DARK_GRAY, self.question_list_rect, 2, border_radius=10)
        
        if len(self.filtered_questions) == 0:
            # No questions message
            if len(self.all_questions) == 0:
                no_q_text = font_medium.render("No questions yet. Add some questions!", True, DARK_GRAY)
            else:
                no_q_text = font_medium.render("No questions match current filters", True, DARK_GRAY)
            screen.blit(no_q_text, (self.question_list_rect.centerx - no_q_text.get_width() // 2,
                                    self.question_list_rect.centery - no_q_text.get_height() // 2))
        else:
            # Draw question items
            item_height = 60
            list_start_y = self.question_list_rect.y + 5
            
            for i in range(self.max_visible_questions):
                q_index = self.scroll_offset + i
                if q_index >= len(self.filtered_questions):
                    break
                
                q = self.filtered_questions[q_index]
                item_y = list_start_y + i * (item_height + 5)
                item_rect = pygame.Rect(self.question_list_rect.x + 5, item_y, 
                                       self.question_list_rect.width - 10, item_height)
                
                # Item background
                is_hovered = item_rect.collidepoint(mouse_pos)
                item_color = (220, 240, 255) if is_hovered else WHITE
                pygame.draw.rect(screen, item_color, item_rect, border_radius=8)
                pygame.draw.rect(screen, DARK_GRAY, item_rect, 1, border_radius=8)
                
                # Question number
                num_text = font_small.render(f"#{q_index + 1}", True, PURPLE)
                screen.blit(num_text, (item_rect.x + 5, item_y + 5))
                
                # Subject and difficulty badges
                badge_y = item_y + 5
                subject_badge = font_small.render(q['subject'], True, WHITE)
                badge_rect = pygame.Rect(item_rect.x + 50, badge_y, subject_badge.get_width() + 10, 18)
                pygame.draw.rect(screen, BLUE, badge_rect, border_radius=5)
                screen.blit(subject_badge, (badge_rect.x + 5, badge_y))
                
                diff_color = GREEN if q['difficulty'] == 'Easy' else ORANGE if q['difficulty'] == 'Medium' else RED
                diff_badge = font_small.render(q['difficulty'], True, WHITE)
                diff_badge_rect = pygame.Rect(badge_rect.right + 5, badge_y, diff_badge.get_width() + 10, 18)
                pygame.draw.rect(screen, diff_color, diff_badge_rect, border_radius=5)
                screen.blit(diff_badge, (diff_badge_rect.x + 5, badge_y))
                
                # Question text (truncated)
                question_text = q['question']
                if len(question_text) > 80:
                    question_text = question_text[:80] + "..."
                q_text = font_small.render(question_text, True, BLACK)
                screen.blit(q_text, (item_rect.x + 5, item_y + 28))
                
                # Correct answer indicator
                correct_text = font_small.render(f"Answer: {q['correct_answer']}", True, GREEN)
                screen.blit(correct_text, (item_rect.x + 5, item_y + 45))
                
                # Edit button
                edit_btn_rect = pygame.Rect(item_rect.right - 140, item_y + 15, 60, 30)
                edit_hover = edit_btn_rect.collidepoint(mouse_pos)
                edit_color = BLUE if not edit_hover else CYAN
                pygame.draw.rect(screen, edit_color, edit_btn_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, edit_btn_rect, 2, border_radius=5)
                edit_text = font_small.render("Edit", True, WHITE)
                screen.blit(edit_text, (edit_btn_rect.x + (edit_btn_rect.width - edit_text.get_width()) // 2,
                                       edit_btn_rect.y + 5))
                
                # Delete button
                delete_btn_rect = pygame.Rect(item_rect.right - 70, item_y + 15, 60, 30)
                delete_hover = delete_btn_rect.collidepoint(mouse_pos)
                delete_color = RED if not delete_hover else ORANGE
                pygame.draw.rect(screen, delete_color, delete_btn_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, delete_btn_rect, 2, border_radius=5)
                delete_text = font_small.render("Delete", True, WHITE)
                screen.blit(delete_text, (delete_btn_rect.x + (delete_btn_rect.width - delete_text.get_width()) // 2,
                                         delete_btn_rect.y + 5))
            
            # Draw scroll indicators
            if len(self.filtered_questions) > self.max_visible_questions:
                # Scroll up button
                up_color = LIGHT_GRAY if self.scroll_offset == 0 else BLUE
                if self.scroll_up_rect.collidepoint(mouse_pos) and self.scroll_offset > 0:
                    up_color = CYAN
                pygame.draw.rect(screen, up_color, self.scroll_up_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, self.scroll_up_rect, 2, border_radius=5)
                up_text = font_small.render("▲", True, WHITE)
                screen.blit(up_text, (self.scroll_up_rect.x + 8, self.scroll_up_rect.y + 5))
                
                # Scroll down button
                max_scroll = max(0, len(self.filtered_questions) - self.max_visible_questions)
                down_color = LIGHT_GRAY if self.scroll_offset >= max_scroll else BLUE
                if self.scroll_down_rect.collidepoint(mouse_pos) and self.scroll_offset < max_scroll:
                    down_color = CYAN
                pygame.draw.rect(screen, down_color, self.scroll_down_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, self.scroll_down_rect, 2, border_radius=5)
                down_text = font_small.render("▼", True, WHITE)
                screen.blit(down_text, (self.scroll_down_rect.x + 8, self.scroll_down_rect.y + 5))
                
                # Scroll position indicator
                scroll_info = font_small.render(
                    f"{self.scroll_offset + 1}-{min(self.scroll_offset + self.max_visible_questions, len(self.filtered_questions))}", 
                    True, DARK_GRAY
                )
                screen.blit(scroll_info, (self.scroll_up_rect.x - 10, self.scroll_up_rect.y - 25))
        
        # Close button
        is_close_hovered = self.cancel_button.collidepoint(mouse_pos)
        close_color = PURPLE if not is_close_hovered else CYAN
        pygame.draw.rect(screen, close_color, self.cancel_button, border_radius=10)
        pygame.draw.rect(screen, BLACK, self.cancel_button, 3, border_radius=10)
        close_text = font_medium.render("Close", True, WHITE)
        screen.blit(close_text, (self.cancel_button.x + (self.cancel_button.width - close_text.get_width()) // 2,
                                 self.cancel_button.y + (self.cancel_button.height - close_text.get_height()) // 2))
        
        # Messages
        if self.success_message:
            success_text = font_small.render(self.success_message, True, GREEN)
            screen.blit(success_text, (self.x + (self.width - success_text.get_width()) // 2, self.y + self.height - 90))
        
        # Delete confirmation dialog
        if self.delete_confirm_index is not None:
            self.draw_delete_confirmation(screen, font_medium, font_small)
    
    def draw_delete_confirmation(self, screen, font_medium, font_small):
        """Draw delete confirmation dialog"""
        # Semi-transparent overlay
        overlay = pygame.Surface((screen.get_width(), screen.get_height()))
        overlay.set_alpha(150)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        # Dialog box
        dialog_width = 400
        dialog_height = 150
        dialog_x = self.x + (self.width - dialog_width) // 2
        dialog_y = self.y + (self.height - dialog_height) // 2
        
        pygame.draw.rect(screen, WHITE, (dialog_x, dialog_y, dialog_width, dialog_height), border_radius=15)
        pygame.draw.rect(screen, RED, (dialog_x, dialog_y, dialog_width, dialog_height), 4, border_radius=15)
        
        # Message
        title_text = font_medium.render("Confirm Delete", True, RED)
        screen.blit(title_text, (dialog_x + (dialog_width - title_text.get_width()) // 2, dialog_y + 20))
        
        msg_text = font_small.render("Are you sure you want to delete this question?", True, BLACK)
        screen.blit(msg_text, (dialog_x + (dialog_width - msg_text.get_width()) // 2, dialog_y + 60))
        
        # Buttons
        mouse_pos = pygame.mouse.get_pos()
        
        confirm_rect = pygame.Rect(dialog_x + dialog_width // 2 - 120, dialog_y + 100, 100, 40)
        confirm_hover = confirm_rect.collidepoint(mouse_pos)
        confirm_color = RED if not confirm_hover else ORANGE
        pygame.draw.rect(screen, confirm_color, confirm_rect, border_radius=8)
        pygame.draw.rect(screen, BLACK, confirm_rect, 2, border_radius=8)
        yes_text = font_medium.render("Yes", True, WHITE)
        screen.blit(yes_text, (confirm_rect.x + (confirm_rect.width - yes_text.get_width()) // 2,
                              confirm_rect.y + 8))
        
        cancel_rect = pygame.Rect(dialog_x + dialog_width // 2 + 20, dialog_y + 100, 100, 40)
        cancel_hover = cancel_rect.collidepoint(mouse_pos)
        cancel_color = LIGHT_GRAY if not cancel_hover else WHITE
        pygame.draw.rect(screen, cancel_color, cancel_rect, border_radius=8)
        pygame.draw.rect(screen, BLACK, cancel_rect, 2, border_radius=8)
        no_text = font_medium.render("No", True, BLACK)
        screen.blit(no_text, (cancel_rect.x + (cancel_rect.width - no_text.get_width()) // 2,
                             cancel_rect.y + 8))
    
    def draw_dropdown(self, screen, font, field_name, is_open, options):
        """Draw dropdown menu"""
        if not is_open:
            return
        
        field_rect = self.fields[field_name]
        mouse_pos = pygame.mouse.get_pos()
        
        for i, option in enumerate(options):
            option_rect = pygame.Rect(
                field_rect.x,
                field_rect.y + field_rect.height + i * 30,
                field_rect.width, 30
            )
            
            is_hovered = option_rect.collidepoint(mouse_pos)
            option_color = CYAN if is_hovered else WHITE
            pygame.draw.rect(screen, option_color, option_rect)
            pygame.draw.rect(screen, BLACK, option_rect, 2)
            
            option_text = font.render(option, True, BLACK)
            screen.blit(option_text, (option_rect.x + 5, option_rect.y + 5))
    
    def draw_wrapped_text(self, screen, text, rect, font, is_active):
        """Draw text with word wrapping"""
        words = text.split(' ')
        lines = []
        current_line = []
        
        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            if font.size(test_line)[0] > rect.width - 10:
                if len(current_line) > 1:
                    current_line.pop()
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    lines.append(test_line)
                    current_line = []
        
        if current_line:
            lines.append(' '.join(current_line))
        
        # Draw lines
        y_offset = rect.y + 5
        for line in lines[:3]:  # Max 3 lines
            line_text = font.render(line, True, BLACK)
            screen.blit(line_text, (rect.x + 5, y_offset))
            y_offset += 20
        
        if len(lines) > 3:
            more_text = font.render("...", True, DARK_GRAY)
            screen.blit(more_text, (rect.x + 5, y_offset))


class Checkbox:
    """Simple checkbox for menu"""
    def __init__(self, x: int, y: int, label: str, checked: bool = True):
        self.x = x
        self.y = y
        self.label = label
        self.checked = checked
        self.size = 20
        self.rect = pygame.Rect(x, y, self.size, self.size)
        self.hover = False
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle click, return True if checkbox was clicked"""
        if self.rect.collidepoint(pos):
            self.checked = not self.checked
            return True
        return False
    
    def handle_hover(self, pos: Tuple[int, int]):
        """Handle hover effect"""
        self.hover = self.rect.collidepoint(pos)
    
    def draw(self, screen, font):
        """Draw the checkbox"""
        # Draw checkbox box
        color = LIGHT_GRAY if self.hover else WHITE
        pygame.draw.rect(screen, color, self.rect, border_radius=3)
        pygame.draw.rect(screen, BLACK, self.rect, 2, border_radius=3)
        
        # Draw checkmark if checked
        if self.checked:
            pygame.draw.line(screen, GREEN, 
                           (self.x + 4, self.y + 10), 
                           (self.x + 8, self.y + 14), 3)
            pygame.draw.line(screen, GREEN, 
                           (self.x + 8, self.y + 14), 
                           (self.x + 16, self.y + 6), 3)
        
        # Draw label text next to checkbox
        label_text = font.render(self.label, True, WHITE)
        screen.blit(label_text, (self.x + self.size + 10, self.y))

class ToggleButton:
    """Toggle button for multi-select subject/difficulty filters"""
    def __init__(self, x: int, y: int, width: int, height: int, label: str, full_label: str = None, active: bool = True):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.label = label  # Abbreviated label for display
        self.full_label = full_label if full_label else label  # Full label for internal use
        self.active = active
        self.rect = pygame.Rect(x, y, width, height)
        self.hover = False
    
    def handle_click(self, pos: Tuple[int, int]) -> bool:
        """Handle click, return True if button was clicked"""
        if self.rect.collidepoint(pos):
            self.active = not self.active
            return True
        return False
    
    def handle_hover(self, pos: Tuple[int, int]):
        """Handle hover effect"""
        self.hover = self.rect.collidepoint(pos)
    
    def draw(self, screen, font):
        """Draw the toggle button"""
        # Determine button color based on state
        if self.active:
            if self.hover:
                bg_color = (0, 180, 0)  # Brighter green on hover
            else:
                bg_color = GREEN  # Green when active
            text_color = WHITE
            border_color = WHITE
        else:
            if self.hover:
                bg_color = (100, 100, 100)  # Lighter gray on hover
            else:
                bg_color = DARK_GRAY  # Dark gray when inactive
            text_color = LIGHT_GRAY
            border_color = LIGHT_GRAY
        
        # Draw button background
        pygame.draw.rect(screen, bg_color, self.rect, border_radius=8)
        pygame.draw.rect(screen, border_color, self.rect, 2, border_radius=8)
        
        # Draw label centered
        label_text = font.render(self.label, True, text_color)
        text_x = self.x + (self.width - label_text.get_width()) // 2
        text_y = self.y + (self.height - label_text.get_height()) // 2
        screen.blit(label_text, (text_x, text_y))

        if self.checked:
            pygame.draw.line(screen, GREEN, 
                           (self.x + 4, self.y + 10), 
                           (self.x + 8, self.y + 14), 3)
            pygame.draw.line(screen, GREEN, 
                           (self.x + 8, self.y + 14), 
                           (self.x + 16, self.y + 6), 3)
        
        # Draw label
        label_text = font.render(self.label, True, WHITE)
        screen.blit(label_text, (self.x + self.size + 10, self.y))



class MenuScreen:
    """Main menu screen with subject and difficulty selection"""
    def __init__(self, screen, question_manager: 'QuestionManager'):
        self.screen = screen
        self.question_manager = question_manager
        self.font_large = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        
        # Load saved settings if available
        self.load_settings()
        
        # Create checkboxes for subjects
        self.subject_checkboxes = []
        subjects = sorted(question_manager.available_subjects)
        start_y = 220
        for i, subject in enumerate(subjects):
            checked = subject in self.question_manager.selected_subjects
            checkbox = Checkbox(150, start_y + i * 35, subject, checked)
            self.subject_checkboxes.append(checkbox)
        
        # Create checkboxes for difficulties
        self.difficulty_checkboxes = []
        difficulties = ['Easy', 'Medium', 'Hard']
        start_y = 220
        for i, difficulty in enumerate(difficulties):
            if difficulty in question_manager.available_difficulties:
                checked = difficulty in self.question_manager.selected_difficulties
                checkbox = Checkbox(550, start_y + i * 35, difficulty, checked)
                self.difficulty_checkboxes.append(checkbox)
        
        # Start button
        self.start_button = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 150, 200, 60)
        self.start_hover = False
        
        self.running = True
        self.start_game = False
    
    def load_settings(self):
        """Load saved settings from file"""
        try:
            settings_path = get_resource_path('game_settings.json')
            with open(settings_path, 'r') as f:
                settings = json.load(f)
                self.question_manager.selected_subjects = set(settings.get('subjects', []))
                self.question_manager.selected_difficulties = set(settings.get('difficulties', []))
                
                # Ensure at least one subject and difficulty is selected
                if not self.question_manager.selected_subjects:
                    self.question_manager.selected_subjects = self.question_manager.available_subjects.copy()
                if not self.question_manager.selected_difficulties:
                    self.question_manager.selected_difficulties = self.question_manager.available_difficulties.copy()
                    
                self.question_manager.update_filtered_questions()
                print("Loaded saved settings")
        except (FileNotFoundError, json.JSONDecodeError):
            print("No saved settings found, using defaults")
    
    def save_settings(self):
        """Save settings to file"""
        try:
            settings_path = get_resource_path('game_settings.json')
            settings = {
                'subjects': list(self.question_manager.selected_subjects),
                'difficulties': list(self.question_manager.selected_difficulties)
            }
            with open(settings_path, 'w') as f:
                json.dump(settings, f)
            print("Settings saved")
        except Exception as e:
            print(f"Could not save settings: {e}")
    
    def handle_events(self):
        """Handle menu events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                self.start_game = False
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = pygame.mouse.get_pos()
                
                # Check subject checkboxes
                for checkbox in self.subject_checkboxes:
                    checkbox.handle_click(mouse_pos)
                
                # Check difficulty checkboxes
                for checkbox in self.difficulty_checkboxes:
                    checkbox.handle_click(mouse_pos)
                
                # Check start button
                if self.start_button.collidepoint(mouse_pos):
                    # Validate selections
                    selected_subjects = {cb.label for cb in self.subject_checkboxes if cb.checked}
                    selected_difficulties = {cb.label for cb in self.difficulty_checkboxes if cb.checked}
                    
                    if selected_subjects and selected_difficulties:
                        self.question_manager.set_filters(selected_subjects, selected_difficulties)
                        self.save_settings()
                        self.start_game = True
                        self.running = False
            
            if event.type == pygame.MOUSEMOTION:
                mouse_pos = pygame.mouse.get_pos()
                
                # Handle hover effects
                for checkbox in self.subject_checkboxes:
                    checkbox.handle_hover(mouse_pos)
                for checkbox in self.difficulty_checkboxes:
                    checkbox.handle_hover(mouse_pos)
                
                self.start_hover = self.start_button.collidepoint(mouse_pos)
    
    def draw(self):
        """Draw menu screen"""
        # Background gradient
        for y in range(SCREEN_HEIGHT):
            color_ratio = y / SCREEN_HEIGHT
            r = int(10 + (30 * color_ratio))
            g = int(10 + (40 * color_ratio))
            b = int(30 + (70 * color_ratio))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        
        # Title
        title_text = self.font_large.render("Brainrot Antidote", True, CYAN)
        self.screen.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, 50))
        
        subtitle_text = self.font_small.render("Select your question preferences", True, WHITE)
        self.screen.blit(subtitle_text, (SCREEN_WIDTH // 2 - subtitle_text.get_width() // 2, 130))
        
        # Subject section
        subject_title = self.font_medium.render("Subjects:", True, YELLOW)
        self.screen.blit(subject_title, (150, 180))
        
        for checkbox in self.subject_checkboxes:
            checkbox.draw(self.screen, self.font_small)
        
        # Difficulty section
        difficulty_title = self.font_medium.render("Difficulty:", True, YELLOW)
        self.screen.blit(difficulty_title, (550, 180))
        
        for checkbox in self.difficulty_checkboxes:
            checkbox.draw(self.screen, self.font_small)
        
        # Instructions
        inst1 = self.font_small.render("Select at least one subject and one difficulty level", True, LIGHT_GRAY)
        inst2 = self.font_small.render("Settings will be saved for next time", True, LIGHT_GRAY)
        self.screen.blit(inst1, (SCREEN_WIDTH // 2 - inst1.get_width() // 2, SCREEN_HEIGHT - 220))
        self.screen.blit(inst2, (SCREEN_WIDTH // 2 - inst2.get_width() // 2, SCREEN_HEIGHT - 190))
        
        # Validation warning
        selected_subjects = sum(1 for cb in self.subject_checkboxes if cb.checked)
        selected_difficulties = sum(1 for cb in self.difficulty_checkboxes if cb.checked)
        
        if selected_subjects == 0 or selected_difficulties == 0:
            warning = self.font_small.render("⚠ Please select at least one subject and difficulty", True, RED)
            self.screen.blit(warning, (SCREEN_WIDTH // 2 - warning.get_width() // 2, SCREEN_HEIGHT - 240))
        
        # Start button
        button_color = GREEN if self.start_hover else (0, 150, 0)
        pygame.draw.rect(self.screen, button_color, self.start_button, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, self.start_button, 3, border_radius=10)
        
        start_text = self.font_medium.render("Start Game", True, WHITE)
        self.screen.blit(start_text, 
                        (self.start_button.x + (self.start_button.width - start_text.get_width()) // 2,
                         self.start_button.y + 12))
        
        pygame.display.flip()
    
    def run(self):
        """Run the menu loop"""
        clock = pygame.time.Clock()
        while self.running:
            self.handle_events()
            self.draw()
            clock.tick(FPS)
        
        return self.start_game


class Game:
    """Main game class"""
    def __init__(self, question_manager: QuestionManager):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Brainrot Antidote")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        # Audio
        self.audio = AudioManager()
        self.audio.play_music()
        
        # Game state
        self.running = True
        self.game_over = False
        self.paused = False
        self.score = 0
        self.high_score = self.load_high_score()
        self.enemies_killed = 0
        self.return_to_menu = False
        
        # Powerup system
        self.powerup_multiplier = 1  # Number of bullets to shoot
        self.powerup_timer = 0  # Time remaining in frames (60 fps)
        self.powerup_active = False
        
        # Question manager (passed from menu)
        self.question_manager = question_manager
        self.current_question = None
        self.question_popup = None
        self.question_cooldown = 0
        
        # Question Manager GUI
        self.question_manager_gui = None
        self.showing_question_manager = False
        
        # Game objects
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        self.antidotes: List[Antidote] = []
        self.enemies: List[Enemy] = []
        self.particles: List[ParticleEffect] = []
        
        # Spawning
        self.spawn_timer = 0 # frames since last spawn
        self.spawn_rate = 90  # frames between spawns
        self.min_spawn_rate = 30 # minimum spawn rate
        self.base_enemy_speed = 1.0 # Base speed of enemies
        self.enemy_speed_increase = 0.01  # Speed increase per enemy killed
    
    
    def load_high_score(self) -> int:
        """Load high score from file"""
        try:
            highscore_path = get_resource_path('highscore.txt')
            with open(highscore_path, 'r') as f:
                return int(f.read())
        except:
            return 0
    
    def save_high_score(self):
        """Save high score to file"""
        try:
            highscore_path = get_resource_path('highscore.txt')
            with open(highscore_path, 'w') as f:
                f.write(str(self.high_score))
        except:
            pass
    
    def spawn_enemy(self):
        """Spawn a new enemy at random edge"""
        side = random.choice(['top', 'left', 'right'])
        speed = self.base_enemy_speed + (self.enemies_killed * self.enemy_speed_increase)
        
        if side == 'top':
            x = random.randint(0, SCREEN_WIDTH - 35)
            y = -50
        elif side == 'left':
            x = -50
            y = random.randint(0, SCREEN_HEIGHT - 45)
        else:  # right
            x = SCREEN_WIDTH + 50
            y = random.randint(0, SCREEN_HEIGHT - 45)
        
        self.enemies.append(Enemy(x, y, speed))
    
    def show_question(self):
        """Show a question popup"""
        if self.question_cooldown <= 0 and not self.game_over:
            question = self.question_manager.get_random_question()
            self.question_popup = QuestionPopup(question, SCREEN_WIDTH, SCREEN_HEIGHT)
            self.paused = True
    
    def handle_question_answer(self):
        """Handle the result of answering a question"""
        if self.question_popup:
            if self.question_popup.correct:
                # Play correct sound
                self.audio.play_sound('correct')
                
                # Add antidotes
                self.player.antidotes = min(self.player.max_antidotes, 
                                           self.player.antidotes + self.question_popup.question.antidotes_reward)
                self.score += 50
                
                # Activate powerup based on difficulty
                difficulty = self.question_popup.question.difficulty
                multiplier = POWERUP_MULTIPLIERS.get(difficulty, 1)
                
                if multiplier > 1:
                    # Activate powerup
                    self.powerup_multiplier = multiplier
                    self.powerup_timer = POWERUP_DURATION * FPS  # Convert to frames
                    self.powerup_active = True
                    self.audio.play_sound('powerup')
                    print(f"Powerup activated! {multiplier}x bullets for {POWERUP_DURATION} seconds")
            else:
                # Play incorrect sound
                self.audio.play_sound('incorrect')
                # Deduct health for wrong answer
                self.player.take_damage(5)
            
            self.question_cooldown = 60  # 1 second cooldown
            pygame.time.wait(1000)  # Show result for 1 second
            self.question_popup = None
            self.paused = False
    
    def handle_events(self):
        """Handle game events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Handle question manager GUI clicks
                if self.showing_question_manager and self.question_manager_gui:
                    mouse_pos = pygame.mouse.get_pos()
                    action = self.question_manager_gui.handle_click(mouse_pos)
                    if action == 'close':
                        self.showing_question_manager = False
                        self.question_manager_gui = None
                        # Reload questions in case they were modified
                        csv_path = get_resource_path('questions.csv')
                        self.question_manager = QuestionManager(csv_path)
                elif self.game_over:
                    mouse_pos = pygame.mouse.get_pos()
                    # Check for restart button
                    restart_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, 
                                              SCREEN_HEIGHT // 2 + 70, 200, 50)
                    # Check for menu button
                    menu_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, 
                                           SCREEN_HEIGHT // 2 + 130, 200, 50)
                    
                    if restart_rect.collidepoint(mouse_pos):
                        self.restart_game()
                    elif menu_rect.collidepoint(mouse_pos):
                        self.return_to_menu = True
                        self.running = False
                elif self.question_popup:
                    # Answer question
                    mouse_pos = pygame.mouse.get_pos()
                    if self.question_popup.handle_click(mouse_pos):
                        self.handle_question_answer()
                elif self.paused and not self.question_popup:
                    # Handle pause menu clicks
                    mouse_pos = pygame.mouse.get_pos()
                    resume_rect, add_q_rect, exit_rect = self.draw_pause_menu()
                    
                    if resume_rect.collidepoint(mouse_pos):
                        # Resume game
                        self.paused = False
                    elif add_q_rect.collidepoint(mouse_pos):
                        # Open question manager GUI
                        self.question_manager_gui = QuestionManagerGUI(SCREEN_WIDTH, SCREEN_HEIGHT)
                        self.showing_question_manager = True
                    elif exit_rect.collidepoint(mouse_pos):
                        # Exit to menu
                        self.return_to_menu = True
                        self.running = False
                else:
                    # Shoot antidote(s) - based on powerup multiplier
                    # Only shoot if player has antidotes (prevent accidental answer clicks)
                    if self.player.antidotes > 0:
                        mouse_pos = pygame.mouse.get_pos()
                        player_center_x = self.player.x + self.player.width // 2
                        player_center_y = self.player.y + self.player.height // 2
                        
                        # Play shoot sound
                        self.audio.play_sound('shoot')
                        
                        # Shoot multiple bullets based on powerup
                        if self.powerup_multiplier == 1:
                            # Normal single shot
                            antidote = Antidote(player_center_x, player_center_y,
                                              mouse_pos[0], mouse_pos[1])
                            self.antidotes.append(antidote)
                        else:
                            # Spread shot based on multiplier
                            base_angle = math.atan2(mouse_pos[1] - player_center_y,
                                                   mouse_pos[0] - player_center_x)
                            
                            # Calculate spread angles
                            if self.powerup_multiplier == 2:
                                spread_angles = [-0.15, 0.15]  # 2 bullets spread
                            else:  # 3x
                                spread_angles = [-0.25, 0, 0.25]  # 3 bullets spread
                            
                            # Create bullets with spread
                            for angle_offset in spread_angles:
                                angle = base_angle + angle_offset
                                # Calculate target position based on angle
                                distance = 500  # Arbitrary distance for direction
                                target_x = player_center_x + math.cos(angle) * distance
                                target_y = player_center_y + math.sin(angle) * distance
                                
                                antidote = Antidote(player_center_x, player_center_y,
                                                  target_x, target_y)
                                self.antidotes.append(antidote)
                        
                        self.player.antidotes -= 1
            
            # Right-click to reload when out of antidotes
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                if not self.game_over and not self.question_popup and self.player.antidotes == 0:
                    self.show_question()
            
            # Handle mouse scroll for question manager GUI
            if event.type == pygame.MOUSEWHEEL:
                if self.showing_question_manager and self.question_manager_gui:
                    self.question_manager_gui.handle_scroll(event.y)
            
            if event.type == pygame.KEYDOWN:
                # Handle question manager GUI key presses
                if self.showing_question_manager and self.question_manager_gui:
                    self.question_manager_gui.handle_keypress(event)
                    # ESC to close question manager
                    if event.key == pygame.K_ESCAPE:
                        self.showing_question_manager = False
                        self.question_manager_gui = None
                        # Reload questions in case they were modified
                        csv_path = get_resource_path('questions.csv')
                        self.question_manager = QuestionManager(csv_path)
                # Spacebar to reload when out of antidotes (but not to skip questions)
                elif event.key == pygame.K_SPACE:
                    if not self.game_over and not self.question_popup and self.player.antidotes == 0:
                        self.show_question()
                elif event.key == pygame.K_r and self.game_over:
                    self.restart_game()
                elif event.key == pygame.K_m and self.game_over:
                    self.return_to_menu = True
                    self.running = False
                elif event.key == pygame.K_ESCAPE and not self.game_over and not self.question_popup:
                    # Toggle pause menu
                    self.paused = not self.paused
    
    def update(self):
        """Update game state"""
        if self.game_over or self.paused:
            return
        
        # Update cooldowns
        if self.question_cooldown > 0:
            self.question_cooldown -= 1
        
        # Update powerup timer
        if self.powerup_active and self.powerup_timer > 0:
            self.powerup_timer -= 1
        
        # Check if powerup expired
        if self.powerup_timer <= 0:
            self.powerup_active = False
            self.powerup_multiplier = 1
           
        
        # Check question timeout
        if self.question_popup and self.question_popup.is_time_up():
            if not self.question_popup.answered:
                self.question_popup.answered = True
                self.question_popup.correct = False
                self.audio.play_sound('incorrect')
                pygame.time.wait(1000)
                self.question_popup = None
                self.paused = False
        
        # Move player
        keys = pygame.key.get_pressed()
        self.player.move(keys, SCREEN_WIDTH, SCREEN_HEIGHT)
        
        # Update antidotes
        for antidote in self.antidotes[:]:
            antidote.update()
            if antidote.is_off_screen(SCREEN_WIDTH, SCREEN_HEIGHT):
                self.antidotes.remove(antidote)
        
        # Update enemies
        for enemy in self.enemies[:]:
            enemy.move_towards_player(self.player.x + self.player.width // 2,
                                     self.player.y + self.player.height // 2)
            
            # Check collision with player
            if enemy.rect.colliderect(self.player.rect):
                self.player.take_damage(10)
                self.enemies.remove(enemy)
                self.particles.append(ParticleEffect(enemy.x, enemy.y, RED))
                
                if not self.player.is_alive():
                    self.game_over = True
                    self.audio.play_sound('gameover')
                    if self.score > self.high_score:
                        self.high_score = self.score
                        self.save_high_score()
        
        # Check antidote-enemy collisions
        for antidote in self.antidotes[:]:
            for enemy in self.enemies[:]:
                if antidote.rect.colliderect(enemy.rect):
                    self.enemies.remove(enemy)
                    self.antidotes.remove(antidote)
                    self.particles.append(ParticleEffect(enemy.x, enemy.y, GREEN))
                    self.audio.play_sound('hit')
                    self.score += 10
                    self.enemies_killed += 1
                    break
        
        # Update particles
        for particle in self.particles[:]:
            particle.update()
            if particle.is_finished():
                self.particles.remove(particle)
        
        # Spawn enemies
        self.spawn_timer += 1
        if self.spawn_timer >= self.spawn_rate:
            self.spawn_enemy()
            self.spawn_timer = 0
            # Increase difficulty
            self.spawn_rate = max(self.min_spawn_rate, 
                                 self.spawn_rate - 2)
    
    def draw(self):
        """Draw game"""
        # Background gradient
        for y in range(SCREEN_HEIGHT):
            color_ratio = y / SCREEN_HEIGHT
            r = int(20 + (40 * color_ratio))
            g = int(20 + (60 * color_ratio))
            b = int(40 + (80 * color_ratio))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        
        # Draw game objects
        self.player.draw(self.screen)
        
        for antidote in self.antidotes:
            antidote.draw(self.screen)
        
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        for particle in self.particles:
            particle.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw question popup
        if self.question_popup:
            self.question_popup.draw(self.screen, self.font_large, 
                                    self.font_medium, self.font_small)
        
        # Draw pause menu
        if self.paused and not self.question_popup and not self.game_over:
            self.draw_pause_menu()
        
        # Draw game over screen
        if self.game_over:
            self.draw_game_over()
        
        # Draw question manager GUI (on top of everything)
        if self.showing_question_manager and self.question_manager_gui:
            self.question_manager_gui.draw(self.screen, self.font_large, 
                                          self.font_medium, self.font_small)
        
        pygame.display.flip()
    
    def draw_ui(self):
        """Draw UI elements"""
        # Score panel
        panel_height = 80
        pygame.draw.rect(self.screen, (0, 0, 0, 128), (0, 0, SCREEN_WIDTH, panel_height))
        
        # Score
        score_text = self.font_medium.render(f"Score: {self.score}", True, YELLOW)
        self.screen.blit(score_text, (20, 15))
        
        # High score
        high_score_text = self.font_small.render(f"High Score: {self.high_score}", True, WHITE)
        self.screen.blit(high_score_text, (20, 50))
        
        # Health bar
        health_x = SCREEN_WIDTH - 220
        health_y = 20
        bar_width = 200
        bar_height = 20
        
        pygame.draw.rect(self.screen, RED, (health_x, health_y, bar_width, bar_height))
        health_width = int((self.player.health / self.player.max_health) * bar_width)
        pygame.draw.rect(self.screen, GREEN, (health_x, health_y, health_width, bar_height))
        pygame.draw.rect(self.screen, WHITE, (health_x, health_y, bar_width, bar_height), 2)
        
        health_text = self.font_small.render(f"Health: {self.player.health}", True, WHITE)
        self.screen.blit(health_text, (health_x, health_y + 25))
        
        # Antidotes
        antidote_text = self.font_medium.render(f"Antidotes: {self.player.antidotes}", True, CYAN)
        self.screen.blit(antidote_text, (SCREEN_WIDTH // 2 - 100, 20))
        
        # Powerup indicator
        if self.powerup_active:
            powerup_y = 100
            powerup_x = SCREEN_WIDTH // 2 - 150
            
            # Powerup box with animated border
            box_width = 300
            box_height = 60
            
            # Animated glow effect
            time_ratio = (self.powerup_timer % 30) / 30.0
            glow_alpha = int(100 + 100 * abs(0.5 - time_ratio))
            
            # Draw powerup box
            pygame.draw.rect(self.screen, PURPLE, 
                           (powerup_x, powerup_y, box_width, box_height), 
                           border_radius=10)
            pygame.draw.rect(self.screen, YELLOW, 
                           (powerup_x, powerup_y, box_width, box_height), 
                           4, border_radius=10)
            
            # Powerup multiplier text
            multiplier_text = self.font_large.render(f"{self.powerup_multiplier}x BULLETS", True, YELLOW)
            text_x = powerup_x + (box_width - multiplier_text.get_width()) // 2
            self.screen.blit(multiplier_text, (text_x, powerup_y + 5))
            
            # Timer bar
            timer_seconds = self.powerup_timer / FPS
            timer_text = self.font_small.render(f"Time: {timer_seconds:.1f}s", True, WHITE)
            self.screen.blit(timer_text, (powerup_x + 10, powerup_y + 35))
            
            # Timer progress bar
            timer_bar_width = box_width - 20
            timer_bar_x = powerup_x + 10
            timer_bar_y = powerup_y + 55
            
            # Background bar
            pygame.draw.rect(self.screen, DARK_GRAY, 
                           (timer_bar_x, timer_bar_y, timer_bar_width, 8))
            
            # Progress bar
            progress = self.powerup_timer / (POWERUP_DURATION * FPS)
            progress_width = int(timer_bar_width * progress)
            
            # Color changes as time runs out
            if progress > 0.5:
                bar_color = GREEN
            elif progress > 0.25:
                bar_color = ORANGE
            else:
                bar_color = RED
            
            pygame.draw.rect(self.screen, bar_color, 
                           (timer_bar_x, timer_bar_y, progress_width, 8))
        
        # Instructions
        if self.player.antidotes == 0:
            instruction = self.font_small.render("Right click or Press SPACE to reload and answer a question!", True, YELLOW)
            self.screen.blit(instruction, (SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT - 30))
    
    def draw_game_over(self):
        """Draw game over screen"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(220)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Game over text
        game_over_text = self.font_large.render("GAME OVER", True, RED)
        self.screen.blit(game_over_text, 
                        (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, 
                         SCREEN_HEIGHT // 2 - 150))
        
        # Final score
        score_text = self.font_medium.render(f"Final Score: {self.score}", True, WHITE)
        self.screen.blit(score_text,
                        (SCREEN_WIDTH // 2 - score_text.get_width() // 2,
                         SCREEN_HEIGHT // 2 - 80))
        
        # High score
        if self.score >= self.high_score:
            hs_text = self.font_medium.render("NEW HIGH SCORE!", True, YELLOW)
        else:
            hs_text = self.font_medium.render(f"High Score: {self.high_score}", True, YELLOW)
        self.screen.blit(hs_text,
                        (SCREEN_WIDTH // 2 - hs_text.get_width() // 2,
                         SCREEN_HEIGHT // 2 - 30))
        
        # Enemies killed
        killed_text = self.font_small.render(f"Brainrot Enemies Eliminated: {self.enemies_killed}", True, GREEN)
        self.screen.blit(killed_text,
                        (SCREEN_WIDTH // 2 - killed_text.get_width() // 2,
                         SCREEN_HEIGHT // 2 + 20))
        
        # Restart button
        restart_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 70, 200, 50)
        pygame.draw.rect(self.screen, GREEN, restart_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, restart_rect, 3, border_radius=10)
        
        restart_text = self.font_medium.render("Restart (R)", True, WHITE)
        self.screen.blit(restart_text,
                        (restart_rect.x + (restart_rect.width - restart_text.get_width()) // 2,
                         restart_rect.y + 10))
        
        # Menu button
        menu_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 130, 200, 50)
        pygame.draw.rect(self.screen, BLUE, menu_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, menu_rect, 3, border_radius=10)
        
        menu_text = self.font_medium.render("Menu (M)", True, WHITE)
        self.screen.blit(menu_text,
                        (menu_rect.x + (menu_rect.width - menu_text.get_width()) // 2,
                         menu_rect.y + 10))
    
    def draw_pause_menu(self):
        """Draw pause menu screen"""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Pause menu title
        pause_text = self.font_large.render("PAUSED", True, CYAN)
        self.screen.blit(pause_text, 
                        (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, 
                         SCREEN_HEIGHT // 2 - 200))
        
        # Resume button
        resume_rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 80, 300, 60)
        mouse_pos = pygame.mouse.get_pos()
        resume_color = GREEN if resume_rect.collidepoint(mouse_pos) else LIGHT_GRAY
        pygame.draw.rect(self.screen, resume_color, resume_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, resume_rect, 3, border_radius=10)
        
        resume_text = self.font_medium.render("Resume", True, BLACK)
        self.screen.blit(resume_text,
                        (resume_rect.x + (resume_rect.width - resume_text.get_width()) // 2,
                         resume_rect.y + 15))
        
        # Add Questions button
        add_q_rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 10, 300, 60)
        add_q_color = BLUE if add_q_rect.collidepoint(mouse_pos) else LIGHT_GRAY
        pygame.draw.rect(self.screen, add_q_color, add_q_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, add_q_rect, 3, border_radius=10)
        
        add_q_text = self.font_medium.render("Add Questions", True, BLACK)
        self.screen.blit(add_q_text,
                        (add_q_rect.x + (add_q_rect.width - add_q_text.get_width()) // 2,
                         add_q_rect.y + 15))
        
        # Exit button
        exit_rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 + 100, 300, 60)
        exit_color = RED if exit_rect.collidepoint(mouse_pos) else LIGHT_GRAY
        pygame.draw.rect(self.screen, exit_color, exit_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, exit_rect, 3, border_radius=10)
        
        exit_text = self.font_medium.render("Exit", True, BLACK)
        self.screen.blit(exit_text,
                        (exit_rect.x + (exit_rect.width - exit_text.get_width()) // 2,
                         exit_rect.y + 15))
        
        # ESC hint
        hint_text = self.font_small.render("Press ESC to resume", True, WHITE)
        self.screen.blit(hint_text,
                        (SCREEN_WIDTH // 2 - hint_text.get_width() // 2,
                         SCREEN_HEIGHT // 2 + 180))
        
        # Return rects for click detection
        return resume_rect, add_q_rect, exit_rect
    
    def restart_game(self):
        """Restart the game"""
        self.game_over = False
        self.paused = False
        self.score = 0
        self.enemies_killed = 0
        
        # Reset powerup state
        self.powerup_multiplier = 1
        self.powerup_timer = 0
        self.powerup_active = False
        
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        self.antidotes = []
        self.enemies = []
        self.particles = []
        self.question_popup = None
        self.question_cooldown = 0
        
        self.spawn_timer = 0
        self.spawn_rate = 120
        self.base_enemy_speed = 1.0
        
        # Restart music
        self.audio.play_music()
    
    def run(self):
        """Main game loop"""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


def main():
    """Main function"""
    # Initialize pygame screen for menu
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Brainrot Antidote")
    
    while True:
        # Load question manager for menu
        csv_path = get_resource_path('questions.csv')
        question_manager = QuestionManager(csv_path)
        
        # Show menu
        menu = MenuScreen(screen, question_manager)
        start_game = menu.run()
        
        if not start_game:
            # User closed the menu
            break
        
        # Start game with selected filters
        game = Game(question_manager)
        game.run()
        
        if not game.return_to_menu:
            # User quit the game
            break


if __name__ == "__main__":
    main()

