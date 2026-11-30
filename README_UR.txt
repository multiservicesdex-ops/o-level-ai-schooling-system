O LEVEL AI SCHOOLING SYSTEM - PRIVATE TEST VERSION 3
===================================================

WINDOWS PAR CHALANE KA TAREEQA:
1. ZIP file ko extract karein.
2. Folder ke andar run_windows.bat par double-click karein.
3. Pehli dafa internet zaroori hai taa-ke Flask install ho.
4. Browser mein http://127.0.0.1:5000 kholein.

DEFAULT ADMIN LOGIN:
Username: admin
Password: Admin@12345
Pehli login ke baad Change password se password foran change karein.

STUDENT DASHBOARD VERSION 3:
- Student apna full name update kar sakta hai.
- Student apni profile picture upload kar sakta hai (PNG/JPG/JPEG/GIF/WEBP, max 2 MB).
- Class 2-8 ke har student ko apni class ke subjects aur topics nazar aate hain.
- Har subject ke lesson cards par Completed / Pending status.
- Overall progress report aur subject-wise completion percentage.
- Total quiz marks (earned / possible) dashboard par.
- Har lesson mein online MCQ practice quiz aur saved result.
- Lesson text par browser/device ki speech voice se Read Aloud / AI Voice Teacher.
- AI Teacher se text mein sawal poochne ka option; live AI answer ke liye ANTHROPIC_API_KEY chahiye.
- Admin ke add kiye hue video, PDF aur website links relevant class/subject mein dikhte hain.
- Tamam class lessons ke quizzes submit karne par completion certificate unlock hota hai.
- Certificate ko Print / Save as PDF kiya ja sakta hai.

ADMIN FEATURES:
- Student accounts create, activate/deactivate aur password reset.
- Lessons add karna (English aur Urdu explanation).
- Class 2 se Class 8 tak Maths, English, Science aur Computer ke har subject mein 20 starter topics.
- Admin har class ke liye alag subjects add kar sakta hai.
- Har class aur subject ke liye YouTube/video, PDF, website ya other resource link add kar sakta hai.
- Results aur quiz attempts dekh sakta hai.

PROGRESS / CERTIFICATE RULE:
- Lesson completed tab count hota hai jab student us lesson ka quiz submit karta hai.
- Certificate tab unlock hota hai jab us student ne apni class ke tamam lesson quizzes submit kar diye hon.
- Quiz marks dashboard par total earned / possible ke roop mein dikhte hain.

AI CONNECTION:
Live AI text answers ke liye environment variable ANTHROPIC_API_KEY set karna hoga.
API key kabhi HTML ya browser JavaScript mein na likhein.
Browser ki voice availability device/browser par depend karti hai; Urdu voice har computer par available nahi hoti.

DATABASE & UPGRADE:
SQLite database school.db automatically banta hai. Existing database mein profile_photo column startup par safely add hota hai.
Purana project replace karne se pehle school.db ka backup zaroor banayein.
Profile photos static/uploads folder mein save hoti hain; is folder ka bhi backup lein.

IMPORTANT:
Ye private testing MVP hai, public production-ready platform nahi. Public launch se pehle HTTPS, production WSGI server, CSRF protection, rate limiting, secure secret key, password reset, privacy policy, automated backups aur security testing zaroori hain. Cambridge curriculum alignment aur lesson accuracy ko official syllabus se verify karein.


AI TEACHER - VERSION 4 UPDATE:
- AI Teacher lesson page har subject (Maths, English, Science, Computer aur admin ke add kiye hue subjects) ke liye available hai.
- Student ka sawal current class, subject aur topic ke context ke saath AI ko bheja jata hai.
- AI response alag English aur Urdu explanations mein dikhaya jata hai.
- English aur Urdu lesson/AI answer ke separate Listen buttons diye gaye hain.
- English voice ke liye browser pehle en-GB (British English), phir en-IN/en-US try karta hai. Urdu ke liye ur-PK, ur-IN aur fallback hi-IN voice try hoti hai.
- Voice options computer/browser mein installed voices par depend karte hain. Urdu voice available na ho to Hindi fallback Urdu script ko sahi tarah pronounce na bhi kar sake.
- Live AI answers ke liye .env ya Windows environment mein ANTHROPIC_API_KEY set karna zaroori hai. API key ko kisi student/browser page mein paste na karein.


AUTOMATIC CLASS SUBJECTS (V5)
- Class 2 se Class 8 tak Maths, English, Science aur Computer automatically enabled hain.
- Student account banate waqt sirf class select karein; subjects manually add nahi karne.
- Purane student accounts ko bhi dashboard open karte waqt default subjects milte hain.
- Admin extra subject kisi specific class mein add kar sakta hai; woh us class ke students ko automatically nazar aayega.


V6 UPDATE — SUBJECT LEARNING LINKS
----------------------------------
Admin Dashboard mein "Add learning link to a subject" section kholein:
1. Class select karein (Class 2–8).
2. Subject select karein. Subject dropdown class ke mutabiq filter hota hai.
3. Link title likhein (yehi title student ko nazar aayega).
4. Type select karein: Video, PDF, Website ya Other.
5. YouTube/PDF/website ka shareable http:// ya https:// link paste karein.
6. Save learning link dabayein. Isi subject mein mazeed links ke liye dobara form bharein.

Student apne dashboard mein apni class ke subjects ke neeche us subject ke links dekhega.
Doosri class ke links student ko nahi dikhte. Admin dashboard ke "Saved learning links"
section se link open ya delete kar sakta hai.

IMPORTANT:
- YouTube ke liye Share > Copy link use karein.
- PDF file ko pehle online hosting par upload karein aur uska shareable URL paste karein.
- Ye package local/private testing ke liye hai. Public launch se pehle production hosting,
  secure SECRET_KEY, HTTPS, backups aur account security configure karein.
