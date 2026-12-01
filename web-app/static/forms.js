"use strict";



document.querySelectorAll("button[data-date]").forEach((button) => 
  {
    
  button.addEventListener("click",() => 
    {

    document.querySelector("#food-date").value=button.dataset.date;

    document.querySelector("#food-label").value=button.dataset.label;

  });
  
});
