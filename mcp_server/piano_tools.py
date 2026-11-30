import random
from datetime import datetime

class PianoTools:
    def generate_treble_clef(self, num_problems=10):
        treble_lines = ["E", "G", "B", "D", "F"]
        treble_spaces = ["F", "A", "C", "E"]
        all_notes = treble_lines + treble_spaces
       
        problems = []
        for i in range(num_problems):
            note = random.choice(all_notes)
            problems.append({"problem_num": i + 1, "note": note})
       
        worksheet = {
            "title": "Treble Clef Worksheet",
            "clef_type": "treble",
            "total_problems": num_problems,
            "problems": problems,
            "answer_key": [f"{p['problem_num']}. {p['note']}" for p in problems]
        }
        return worksheet
   
    def generate_bass_clef(self, num_problems=10):
        bass_lines = ["G", "B", "D", "F", "A"]
        bass_spaces = ["A", "C", "E", "G"]
        all_notes = bass_lines + bass_spaces
       
        problems = []
        for i in range(num_problems):
            note = random.choice(all_notes)
            problems.append({"problem_num": i + 1, "note": note})
       
        worksheet = {
            "title": "Bass Clef Worksheet",
            "clef_type": "bass",
            "total_problems": num_problems,
            "problems": problems,
            "answer_key": [f"{p['problem_num']}. {p['note']}" for p in problems]
        }
        return worksheet
   
    def generate_mixed_clef(self, num_problems=10):
        treble_lines = ["E", "G", "B", "D", "F"]
        treble_spaces = ["F", "A", "C", "E"]
        bass_lines = ["G", "B", "D", "F", "A"]
        bass_spaces = ["A", "C", "E", "G"]
       
        all_treble = treble_lines + treble_spaces
        all_bass = bass_lines + bass_spaces
       
        problems = []
        for i in range(num_problems):
            if i % 2 == 0:
                note = random.choice(all_treble)
                clef = "treble"
            else:
                note = random.choice(all_bass)
                clef = "bass"
            problems.append({"problem_num": i + 1, "note": note, "clef": clef})
       
        worksheet = {
            "title": "Mixed Clef Worksheet",
            "clef_type": "mixed",
            "total_problems": num_problems,
            "problems": problems,
            "answer_key": [f"{p['problem_num']}. {p['note']}" for p in problems]
        }
        return worksheet
   
    def save_worksheet(self, worksheet, filename=None):
        import os
        if filename is None:
            filename = f"worksheet_{worksheet['clef_type']}.txt"
       
        filepath = f"worksheets/{worksheet['clef_type']}/{filename}"
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
       
        with open(filepath, 'w') as f:
            f.write(worksheet['title'] + "\n")
            f.write(f"Problems: {worksheet['total_problems']}\n")
            f.write("Answer Key:\n")
            for answer in worksheet['answer_key']:
                f.write(f"  {answer}\n")
       
        return {"status": "success", "filepath": filepath}

piano_tools = PianoTools()
