import nltk
import random
from nltk.corpus import wordnet
from nltk.tokenize import sent_tokenize, word_tokenize
from flask import Flask, request, render_template, url_for ,session, redirect
import json
from sklearn.feature_extraction.text import TfidfVectorizer
#the program to generate the quiz
def extract_keywords(text, top_n=15):
    vectorizer = TfidfVectorizer(stop_words='english')
    X = vectorizer.fit_transform([text])
    scores = zip(vectorizer.get_feature_names_out(), X.toarray()[0])
    sorted_scores = sorted(scores, key=lambda x: x[1], reverse=True)
    return [word for word, score in sorted_scores[1:top_n]]
def get_distractors_wordnet(word):
    distractors = set()
    #meaning
    for syn in wordnet.synsets(word):
        #words based on those meaning
        for lemma in syn.lemmas():
            if lemma.name().lower() != word.lower():
                distractors.add(lemma.name().replace('_', ' '))
    return list(distractors)[:3]


def generate_mcqs(text):
    questions = []
    asked=set()
    sentences = sent_tokenize(text)
    for sent in sentences:
        words = word_tokenize(sent)
        tagged = nltk.pos_tag(words)
        #or word.lower() in key_words
        key_words=extract_keywords(text)
        for word, tag in tagged:
            if (tag in ["NNP","NN"]) and word.lower() not in asked:
                asked.add(word.lower())
                distractors = get_distractors_wordnet(word)
                if distractors:
                    question = sent.replace(word, '_____')
                    options = distractors + [word]
                    random.shuffle(options)
                    questions.append({
                        'question': question,
                        'options': options,
                        'answer': word
                    })
                else:
                    question = sent.replace(word, '_____')
                    questions.append({
                        'question': question,
                        'options': [word],
                        'answer': word
                    })
   
                break  # one question per sentence
    return questions
# the flask application
app = Flask(__name__)
app.secret_key='notaadesh'
@app.route('/',methods=['GET','POST'])
def start_page():
    #session['update']=False
    if request.method=="POST":
        answer=request.form["choice"]
        if answer=="new_notes":
            return redirect(url_for('input_file'))
        elif answer=="exist_notes":
            return redirect(url_for('choose_file_for_quiz'))
        elif answer=="delete_notes":
            return redirect(url_for('delete_file'))
       
    return  render_template('start_page.html')



@app.route('/delete_file',methods=['GET','POST'])
def delete_file():
    with open("/Users/blsudhir/Desktop/my_flask_app/data.json", "r") as file:
        data = json.load(file)
    with open("/Users/blsudhir/Desktop/my_flask_app/data.json", "w") as file:
        json.dump(data, file, indent=4)
    html_code=f"""<head><link rel="stylesheet" href="{url_for('static', filename='delete.css')}"></head><h1> choose </h1><form method='POST'>"""
    for key in data:
        html_code+=f"""<label class="checkbox-label"><input type='checkbox' value={key} name='file'> {key}</label> <br>"""
    html_code+=f"""<button type='submit'> submit </button></form>"""
    if request.method=='POST':
        temp_key=request.form.getlist('file')
        for keys in temp_key:
            del data[keys]
        with open("data.json", "w") as file:
            json.dump(data, file, indent=4)
        return redirect(url_for('start_page'))
    return html_code
    
#/Users/blsudhir/Desktop/my_flask_app/
@app.route('/choose_file_for_quiz',methods=['GET','POST'])
def choose_file_for_quiz():
    with open("data.json", "r") as file:
        data = json.load(file)
    #data["is_active"] = True
    with open("/Users/blsudhir/Desktop/my_flask_app/data.json", "w") as file:
        json.dump(data, file, indent=4)
    html_code=f"""<head><link rel="stylesheet" href="{ url_for('static', filename='choose.css') }"></head><h1> choose </h1><form method='POST'>"""
    for key in data:
        html_code+=f"""<label class="radio-label"><input type='radio' value={key} name='file'> {key} <br></label>"""
    html_code+=f"""<button type='submit'> submit </button></form>"""
    if request.method=='POST':
        temp_key=request.form['file']
        session['num1']=data[temp_key]
        return redirect(url_for('submit'))
    return html_code



@app.route('/input_file', methods=['GET', 'POST'])
def input_file():
    result = None
    ques=None
    with open("data.json", "r") as file:
        data = json.load(file)
    if request.method == 'POST':
        try:
            text=request.form['num1']
            text2=request.form['file_name']
            text2=text2.replace(" ","_")
            ques=generate_mcqs(text)
            session['num1']=request.form['num1']
            data[text2]=text
            with open("data.json", "w") as file:
                json.dump(data, file, indent=4)
            return redirect(url_for('submit'))
        except ValueError:
            result = "Invalid input!"
    if ques is not None and len(ques)!=0:
        return render_template('index.html', ques=ques)
    else:
        return render_template('index.html', ques=None)



@app.route('/submit', methods=['GET', 'POST'])
def submit():
    
    text=session.get('num1')
    ques=generate_mcqs(text)
    html_code=f"""<head><link rel="stylesheet" href="{ url_for('static', filename='submit_ui.css') }"></head><h1>QUIZ BASED ON THE NOTES </h1><br><form  method='POST'>"""
    for i in range(len(ques)):
        temp_ques=ques[i]['question']
        html_code+=f"""<h2>{temp_ques}</h2><br>"""
        if len(ques[i]['options'])==1:
            temp_option=ques[i]['options'][0]
            temp_name="radio"+str(i)
            html_code+=f"""<input type='text' name={temp_name} class='small-text-box' ><br>"""
        else:
            
            for j in range(len(ques[i]['options'])):
                
                temp_option=ques[i]['options'][j]
                temp_name="radio"+str(i)
                html_code+=f"""<label class='radio-label'><input type='radio' name={temp_name} value={temp_option}>{temp_option}<br></label>"""
    html_code+="""<button type='submit'> Submit your answers </button></form>"""
    if request.method == 'POST':
        for i in range(len(ques)):
            session["radio"+str(i)]=request.form["radio"+str(i)]
        return redirect(url_for('results'))
            
    return html_code
@app.route('/results', methods=['GET', 'POST'])
def results():
    text=session.get('num1')
    ques=generate_mcqs(text)
    points=0
    html_code="<h1> your answer's </h1><br>"
    for i in range(len(ques)):
        temp_ans=session.get('radio'+str(i))
        if temp_ans.lower()==ques[i]['answer'].lower():
            points+=1
            
    score=(points/len(ques))*100
    session.pop('num1', None)
    return f"""<h1> Your Results of your Quiz is here !</h1>
    <link rel="stylesheet" href="{ url_for('static', filename='result_ui.css') }">

<div class="score-container">
    <div class="score-label">
        Score: {points}/{len(ques)}
    </div>
    <div class="progress-bar">
        <div class="progress-fill" style="width: {score}%;"></div>
    </div>
</div>

    """


    


if __name__ == '__main__':
    app.run(debug=True,port=5001)


