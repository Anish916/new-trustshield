/**
 * Shared India state/UT → city dataset used by every searchable city
 * dropdown across the app (Create Request form, Agreements form, etc.).
 *
 * Lists cover each state/UT's district headquarters plus other major
 * towns/cities, so the dropdown for a given state shows a broad,
 * practical set rather than only the 4-5 biggest metros.
 *
 * Exposed as `window.INDIA_STATE_CITIES` — a plain object of
 * `{ "State Name": ["City 1", "City 2", ...] }`.
 */
(function (global) {
  var INDIA_STATE_CITIES = {
    "Andhra Pradesh": [
      "Visakhapatnam", "Vijayawada", "Guntur", "Nellore", "Tirupati", "Kurnool",
      "Kadapa", "Kakinada", "Rajahmundry", "Anantapur", "Eluru", "Ongole",
      "Chittoor", "Machilipatnam", "Srikakulam", "Vizianagaram", "Proddatur",
      "Tenali", "Adoni", "Madanapalle", "Guntakal", "Hindupur", "Nandyal",
      "Bhimavaram", "Tadepalligudem", "Tadipatri", "Chilakaluripet", "Amalapuram"
    ],
    "Arunachal Pradesh": [
      "Itanagar", "Naharlagun", "Tawang", "Ziro", "Pasighat", "Bomdila",
      "Along (Aalo)", "Changlang", "Tezu", "Roing", "Namsai", "Khonsa",
      "Yingkiong", "Anini", "Daporijo", "Seppa"
    ],
    "Assam": [
      "Guwahati", "Silchar", "Dibrugarh", "Jorhat", "Nagaon", "Tinsukia",
      "Tezpur", "Bongaigaon", "Karimganj", "Sivasagar", "Goalpara", "Barpeta",
      "North Lakhimpur", "Dhubri", "Diphu", "Golaghat", "Hailakandi", "Kokrajhar",
      "Nalbari", "Mangaldoi", "Haflong", "Morigaon", "Dhemaji"
    ],
    "Bihar": [
      "Patna", "Gaya", "Bhagalpur", "Muzaffarpur", "Purnia", "Darbhanga",
      "Bihar Sharif", "Arrah", "Begusarai", "Katihar", "Munger", "Chhapra",
      "Danapur", "Saharsa", "Hajipur", "Sasaram", "Dehri", "Siwan",
      "Motihari", "Bettiah", "Bagaha", "Kishanganj", "Jamalpur", "Buxar",
      "Jehanabad", "Aurangabad", "Nawada", "Madhubani", "Samastipur", "Gopalganj"
    ],
    "Chhattisgarh": [
      "Raipur", "Bhilai", "Bilaspur", "Korba", "Rajnandgaon", "Durg",
      "Jagdalpur", "Raigarh", "Ambikapur", "Mahasamund", "Dhamtari", "Chirmiri",
      "Janjgir", "Kanker", "Kawardha", "Jashpur", "Bemetara", "Baloda Bazar",
      "Bijapur", "Dantewada", "Kondagaon", "Mungeli"
    ],
    "Goa": [
      "Panaji", "Margao", "Vasco da Gama", "Mapusa", "Ponda", "Bicholim",
      "Curchorem", "Sanquelim", "Cuncolim", "Canacona", "Valpoi", "Pernem"
    ],
    "Gujarat": [
      "Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar",
      "Junagadh", "Gandhinagar", "Anand", "Nadiad", "Mehsana", "Morbi",
      "Surendranagar", "Bharuch", "Vapi", "Navsari", "Veraval", "Porbandar",
      "Godhra", "Patan", "Palanpur", "Valsad", "Bhuj", "Gandhidham",
      "Botad", "Amreli", "Himatnagar", "Dahod", "Ankleshwar", "Anjar"
    ],
    "Haryana": [
      "Faridabad", "Gurugram", "Panipat", "Ambala", "Rohtak", "Hisar",
      "Karnal", "Sonipat", "Panchkula", "Yamunanagar", "Bhiwani", "Sirsa",
      "Bahadurgarh", "Jind", "Thanesar", "Kaithal", "Rewari", "Palwal",
      "Narnaul", "Fatehabad", "Gohana", "Tohana", "Kurukshetra", "Charkhi Dadri"
    ],
    "Himachal Pradesh": [
      "Shimla", "Dharamshala", "Mandi", "Solan", "Kullu", "Bilaspur",
      "Hamirpur", "Una", "Chamba", "Nahan", "Kangra", "Baddi", "Nalagarh",
      "Palampur", "Manali", "Keylong", "Reckong Peo"
    ],
    "Jharkhand": [
      "Ranchi", "Jamshedpur", "Dhanbad", "Bokaro", "Deoghar", "Hazaribagh",
      "Giridih", "Ramgarh", "Medininagar (Daltonganj)", "Chaibasa", "Phusro",
      "Dumka", "Godda", "Sahibganj", "Gumla", "Lohardaga", "Chatra",
      "Koderma", "Simdega", "Jhumri Telaiya", "Pakur", "Khunti"
    ],
    "Karnataka": [
      "Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Belagavi", "Kalaburagi",
      "Davanagere", "Ballari", "Vijayapura", "Shivamogga", "Tumakuru", "Raichur",
      "Bidar", "Hospet", "Hassan", "Udupi", "Bagalkot", "Chitradurga",
      "Kolar", "Mandya", "Chikkamagaluru", "Gadag", "Haveri", "Koppal",
      "Karwar", "Robertsonpet (KGF)", "Ranebennuru", "Sirsi"
    ],
    "Kerala": [
      "Thiruvananthapuram", "Kochi", "Kozhikode", "Thrissur", "Kollam",
      "Alappuzha", "Palakkad", "Kannur", "Kottayam", "Malappuram", "Kasaragod",
      "Pathanamthitta", "Idukki", "Ernakulam", "Thalassery", "Manjeri",
      "Ponnani", "Vatakara", "Kanhangad", "Neyyattinkara", "Kayamkulam", "Guruvayur"
    ],
    "Madhya Pradesh": [
      "Indore", "Bhopal", "Jabalpur", "Gwalior", "Ujjain", "Sagar",
      "Dewas", "Satna", "Ratlam", "Rewa", "Murwara (Katni)", "Singrauli",
      "Burhanpur", "Khandwa", "Bhind", "Chhindwara", "Guna", "Shivpuri",
      "Vidisha", "Damoh", "Mandsaur", "Neemuch", "Hoshangabad (Narmadapuram)",
      "Itarsi", "Sehore", "Betul", "Seoni", "Balaghat", "Chhatarpur",
      "Tikamgarh", "Shahdol", "Anuppur", "Morena", "Datia"
    ],
    "Maharashtra": [
      "Mumbai", "Pune", "Nagpur", "Thane", "Nashik", "Aurangabad (Chhatrapati Sambhajinagar)",
      "Solapur", "Kolhapur", "Amravati", "Navi Mumbai", "Akola", "Latur",
      "Dhule", "Ahmednagar", "Chandrapur", "Jalgaon", "Bhiwandi", "Nanded",
      "Sangli", "Malegaon", "Satara", "Ichalkaranji", "Parbhani", "Jalna",
      "Wardha", "Yavatmal", "Osmanabad", "Beed", "Ratnagiri", "Panvel",
      "Karad", "Baramati", "Gondia", "Buldhana", "Washim", "Hingoli",
      "Palghar", "Alibag", "Vasai-Virar"
    ],
    "Manipur": [
      "Imphal", "Thoubal", "Bishnupur", "Churachandpur", "Kakching",
      "Senapati", "Ukhrul", "Tamenglong", "Jiribam", "Moreh", "Kangpokpi"
    ],
    "Meghalaya": [
      "Shillong", "Tura", "Nongstoin", "Jowai", "Baghmara", "Williamnagar",
      "Nongpoh", "Resubelpara", "Mairang", "Khliehriat"
    ],
    "Mizoram": [
      "Aizawl", "Lunglei", "Saiha", "Champhai", "Kolasib", "Serchhip",
      "Mamit", "Lawngtlai", "Khawzawl", "Saitual"
    ],
    "Nagaland": [
      "Kohima", "Dimapur", "Mokokchung", "Tuensang", "Wokha", "Zunheboto",
      "Mon", "Phek", "Peren", "Kiphire", "Longleng"
    ],
    "Odisha": [
      "Bhubaneswar", "Cuttack", "Rourkela", "Berhampur", "Sambalpur",
      "Puri", "Balasore", "Bhadrak", "Baripada", "Jharsuguda", "Angul",
      "Bargarh", "Rayagada", "Koraput", "Jeypore", "Bolangir", "Dhenkanal",
      "Kendrapara", "Jajpur", "Nabarangpur", "Paradip", "Talcher", "Sunabeda"
    ],
    "Punjab": [
      "Ludhiana", "Amritsar", "Jalandhar", "Patiala", "Bathinda", "Mohali",
      "Hoshiarpur", "Pathankot", "Moga", "Firozpur", "Batala", "Rajpura",
      "Kapurthala", "Sangrur", "Barnala", "Faridkot", "Muktsar", "Fazilka",
      "Gurdaspur", "Nawanshahr (SBS Nagar)", "Mansa", "Ropar (Rupnagar)",
      "Zirakpur", "Khanna", "Malerkotla"
    ],
    "Rajasthan": [
      "Jaipur", "Jodhpur", "Kota", "Bikaner", "Ajmer", "Udaipur",
      "Bhilwara", "Alwar", "Bharatpur", "Sikar", "Pali", "Sri Ganganagar",
      "Kishangarh", "Baran", "Dhaulpur", "Tonk", "Beawar", "Hanumangarh",
      "Churu", "Jhunjhunu", "Jaisalmer", "Barmer", "Nagaur", "Chittorgarh",
      "Banswara", "Dungarpur", "Sawai Madhopur", "Bundi", "Jhalawar", "Karauli"
    ],
    "Sikkim": [
      "Gangtok", "Namchi", "Gyalshing (Geyzing)", "Mangan", "Rangpo",
      "Jorethang", "Singtam", "Pakyong", "Soreng"
    ],
    "Tamil Nadu": [
      "Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem",
      "Tirunelveli", "Tiruppur", "Erode", "Vellore", "Thoothukudi (Tuticorin)",
      "Dindigul", "Thanjavur", "Ranipet", "Nagercoil", "Karur", "Kanchipuram",
      "Cuddalore", "Kumbakonam", "Tiruvannamalai", "Pollachi", "Hosur",
      "Sivakasi", "Namakkal", "Rajapalayam", "Pudukkottai", "Nagapattinam",
      "Ariyalur", "Krishnagiri", "Dharmapuri", "Villupuram", "Virudhunagar",
      "Theni", "Ramanathapuram", "Perambalur"
    ],
    "Telangana": [
      "Hyderabad", "Warangal", "Nizamabad", "Khammam", "Karimnagar",
      "Ramagundam", "Mahbubnagar", "Nalgonda", "Adilabad", "Suryapet",
      "Miryalaguda", "Siddipet", "Jagtial", "Mancherial", "Kamareddy",
      "Sangareddy", "Medak", "Nirmal", "Bhongir", "Wanaparthy", "Vikarabad",
      "Jangaon", "Kothagudem"
    ],
    "Tripura": [
      "Agartala", "Dharmanagar", "Udaipur", "Kailashahar", "Belonia",
      "Khowai", "Ambassa", "Sonamura", "Kamalpur", "Teliamura"
    ],
    "Uttar Pradesh": [
      "Lucknow", "Kanpur", "Ghaziabad", "Agra", "Varanasi", "Meerut",
      "Prayagraj (Allahabad)", "Noida", "Bareilly", "Aligarh", "Moradabad",
      "Saharanpur", "Gorakhpur", "Faizabad (Ayodhya)", "Jhansi", "Mathura",
      "Firozabad", "Muzaffarnagar", "Rampur", "Shahjahanpur", "Farrukhabad",
      "Mirzapur", "Bulandshahr", "Sitapur", "Etawah", "Raebareli", "Orai",
      "Sultanpur", "Fatehpur", "Basti", "Hardoi", "Unnao", "Jaunpur",
      "Ghazipur", "Azamgarh", "Bijnor", "Budaun", "Deoria", "Gonda",
      "Hapur", "Bahraich", "Lakhimpur", "Amroha", "Greater Noida",
      "Kannauj", "Pilibhit", "Etah", "Auraiya", "Banda"
    ],
    "Uttarakhand": [
      "Dehradun", "Haridwar", "Roorkee", "Haldwani", "Rudrapur",
      "Kashipur", "Rishikesh", "Ramnagar", "Pithoragarh", "Almora",
      "Nainital", "Mussoorie", "Kotdwar", "Srinagar (Garhwal)", "Tehri",
      "Pauri", "Bageshwar", "Champawat", "Uttarkashi", "Vikasnagar"
    ],
    "West Bengal": [
      "Kolkata", "Asansol", "Siliguri", "Durgapur", "Bardhaman (Burdwan)",
      "Malda", "Baharampur", "Habra", "Kharagpur", "Shantipur", "Raiganj",
      "Bankura", "Chakdaha", "Darjeeling", "Alipurduar", "Jalpaiguri",
      "Cooch Behar", "Purulia", "Krishnanagar", "Nabadwip", "Medinipur",
      "Jhargram", "Haldia", "Ranaghat", "Barasat", "Basirhat", "Balurghat",
      "Suri", "Bolpur", "Kalyani"
    ],
    "Andaman and Nicobar Islands": [
      "Port Blair", "Diglipur", "Mayabunder", "Rangat", "Car Nicobar", "Havelock (Swaraj Dweep)"
    ],
    "Chandigarh": ["Chandigarh"],
    "Dadra and Nagar Haveli and Daman and Diu": [
      "Daman", "Diu", "Silvassa", "Amli", "Naroli"
    ],
    "Delhi": [
      "New Delhi", "North Delhi", "South Delhi", "East Delhi", "West Delhi",
      "North East Delhi", "North West Delhi", "South East Delhi",
      "South West Delhi", "Central Delhi", "Shahdara", "Dwarka",
      "Rohini", "Najafgarh"
    ],
    "Jammu and Kashmir": [
      "Srinagar", "Jammu", "Anantnag", "Baramulla", "Sopore", "Kathua",
      "Udhampur", "Pulwama", "Kupwara", "Rajouri", "Poonch", "Budgam",
      "Bandipora", "Ganderbal", "Kulgam", "Shopian", "Doda", "Kishtwar", "Samba"
    ],
    "Ladakh": ["Leh", "Kargil", "Nubra", "Zanskar", "Diskit"],
    "Lakshadweep": ["Kavaratti", "Agatti", "Amini", "Andrott", "Minicoy", "Kadmat"],
    "Puducherry": [
      "Pondicherry", "Ozhukarai", "Karaikal", "Yanam", "Mahe", "Villianur"
    ]
  };

  global.INDIA_STATE_CITIES = INDIA_STATE_CITIES;
})(typeof window !== "undefined" ? window : this);
